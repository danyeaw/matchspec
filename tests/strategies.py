import re

from hypothesis import strategies as st

MAX_NAME_LENGTH = 64
MAX_VERSION_LENGTH = 64
MAX_BUILD_LENGTH = 64
MAX_PROPERTY_VALUE_LENGTH = 64
MAX_VERSION_INT = 2**31 - 1

DISTRIBUTABLE_NAME_RE = re.compile(
    r"^(([a-z0-9])|([a-z0-9_](?!_)))[._-]?([a-z0-9]+(\.|-|_|$))*$",
    re.IGNORECASE,
)
VIRTUAL_NAME_RE = re.compile(
    r"^__[a-z0-9][._-]?([a-z0-9]+(\.|-|_|$))*$",
    re.IGNORECASE,
)

_BASE_NAME_STRATEGY = st.one_of(
    st.from_regex(DISTRIBUTABLE_NAME_RE, fullmatch=True),
    st.from_regex(VIRTUAL_NAME_RE, fullmatch=True),
)
NAME_STRATEGY = st.one_of(
    _BASE_NAME_STRATEGY,
    _BASE_NAME_STRATEGY.map(lambda name: f"{name}*"),
    _BASE_NAME_STRATEGY.map(lambda name: f"*{name}"),
    _BASE_NAME_STRATEGY.map(lambda name: f"*{name}*"),
    _BASE_NAME_STRATEGY.map(lambda name: f"*-{name}"),
    _BASE_NAME_STRATEGY.map(lambda name: f"{name}-*"),
).filter(lambda name: len(name) <= MAX_NAME_LENGTH)

TRAILING_SPACES_STRATEGY = st.text(alphabet=" \t\r\n", max_size=8)
COMMENT_STRATEGY = st.text(alphabet="abcXYZ \t\r\n", max_size=20)

VERSION_PREFIXES = [" ", "=", "==", "!=", "~=", "<=", ">=", "<", ">"]
SPACED_OPERATORS = ["=", "==", "!=", "~=", "<", ">", "<=", ">="]
BOOLEAN_OPERATORS = ["==", "!=", "~=", "<", ">", "<=", ">="]
LEADING_BOOLEAN_OPERATORS = ["=", *BOOLEAN_OPERATORS]
BRACKET_VERSION_PREFIXES = ["", "=", "==", "!=", "~=", "<", ">", "<=", ">="]
QUOTE_CHARS = ["'", '"']

VERSION_COMPONENT_STRATEGY = st.one_of(
    st.from_regex(r"[A-Za-z0-9]{1,9}", fullmatch=True),
    st.from_regex(
        r"[0-9]{0,3}(alpha|beta|preview|post|dev|pre|rc|[A-Za-z]{1,4})[0-9]{0,3}",
        fullmatch=True,
    ),
    st.from_regex(r"[A-Za-z]{1,6}[0-9]{0,6}", fullmatch=True),
)
VERSION_SEPARATOR_STRATEGY = st.sampled_from([".", "_", "-"])


@st.composite
def version_segments(draw) -> str:
    parts = [draw(VERSION_COMPONENT_STRATEGY)]
    for _ in range(draw(st.integers(min_value=0, max_value=3))):
        parts.append(draw(VERSION_SEPARATOR_STRATEGY))
        parts.append(draw(VERSION_COMPONENT_STRATEGY))
    if draw(st.booleans()):
        parts.append("_")
    return "".join(parts)


@st.composite
def version_literals(draw) -> str:
    epoch = ""
    if draw(st.booleans()):
        epoch = f"{draw(st.integers(min_value=1, max_value=MAX_VERSION_INT))}!"
    main = draw(version_segments())
    local = ""
    if draw(st.booleans()):
        local = f"+{draw(version_segments())}"
    return f"{epoch}{main}{local}"


VERSION_LITERAL_STRATEGY = version_literals().filter(
    lambda version: len(version) <= MAX_VERSION_LENGTH
)
VERSION_STRATEGY = st.one_of(
    VERSION_LITERAL_STRATEGY,
    VERSION_LITERAL_STRATEGY.map(lambda version: f"{version}*"),
    VERSION_LITERAL_STRATEGY.map(lambda version: f"{version}.*"),
).filter(lambda version: len(version) <= MAX_VERSION_LENGTH)

BUILD_STRATEGY = st.one_of(
    st.sampled_from(["4", "py39h456789a_0"]),
    st.from_regex(r"[a-zA-Z0-9_.+]+", fullmatch=True),
).filter(lambda build: len(build) <= MAX_BUILD_LENGTH)

SUBDIR_STRATEGY = st.from_regex(r"[a-z0-9]+(?:-[a-z0-9]+)*", fullmatch=True)
BRACKET_SUBDIR_PREFIXES = ["", "="]


@st.composite
def channel_paths(draw) -> str:
    segments = draw(st.lists(NAME_STRATEGY, min_size=1, max_size=4))
    return "/".join(segments)


@st.composite
def channel_urls(draw) -> str:
    host = draw(NAME_STRATEGY)
    path = draw(channel_paths())
    trailing = draw(st.sampled_from(["", "/"]))
    return f"https://{host}.example.com/{path}{trailing}"


CHANNEL_BASE_STRATEGY = st.one_of(NAME_STRATEGY, channel_paths())
SUBDIR_GLOB_STRATEGY = st.one_of(SUBDIR_STRATEGY, st.just("*"))


@st.composite
def channel_subdirs(draw) -> tuple[str, str]:
    channel = draw(CHANNEL_BASE_STRATEGY)
    subdir = draw(SUBDIR_GLOB_STRATEGY)
    return channel, subdir


@st.composite
def channel_with_subdirs(draw) -> str:
    channel, subdir = draw(channel_subdirs())
    return f"{channel}/{subdir}"


@st.composite
def url_channel_with_subdirs(draw) -> str:
    host = draw(NAME_STRATEGY)
    path = draw(channel_paths())
    subdir = draw(SUBDIR_STRATEGY)
    return f"https://{host}.example.com/{path}/{subdir}"


URL_EXTENSIONS = [".conda", ".tar.bz2", ".whl"]
URL_VERSION_STRATEGY = st.one_of(
    VERSION_LITERAL_STRATEGY.filter(lambda version: "-" not in version),
    VERSION_LITERAL_STRATEGY.filter(
        lambda version: "-" not in version and "!" in version
    ).map(lambda version: version.replace("!", "%21")),
).filter(lambda version: len(version) <= MAX_VERSION_LENGTH)


@st.composite
def package_filenames(draw) -> str:
    name = draw(NAME_STRATEGY)
    version = draw(URL_VERSION_STRATEGY)
    build = draw(BUILD_STRATEGY)
    extension = draw(st.sampled_from(URL_EXTENSIONS))
    return f"{name}-{version}-{build}{extension}"


@st.composite
def package_urls(draw) -> str:
    scheme = draw(st.sampled_from(["http", "https"]))
    host = draw(NAME_STRATEGY)
    path = draw(channel_paths())
    subdir = draw(SUBDIR_STRATEGY)
    filename = draw(package_filenames())
    return f"{scheme}://{host}.example.com/{path}/{subdir}/{filename}"


PATH_SEGMENT_STRATEGY = st.text(
    alphabet="abcdefghijklmnopqrstuvwxyz0123456789 ñçêáôß",
    min_size=1,
    max_size=10,
).filter(lambda segment: segment.strip())


@st.composite
def package_paths(draw) -> str:
    directories = draw(st.lists(PATH_SEGMENT_STRATEGY, min_size=1, max_size=3))
    filename = draw(package_filenames())
    style = draw(
        st.sampled_from(
            [
                "bare",
                "relative",
                "absolute",
                "file_url",
                "windows_relative",
                "windows_drive",
                "windows_unc",
            ]
        )
    )
    if style == "bare":
        return filename
    if style == "relative":
        return "/".join([*directories, filename])
    if style == "absolute":
        return "/" + "/".join([*directories, filename])
    if style == "file_url":
        return "file:///" + "/".join([*directories, filename])
    if style == "windows_relative":
        return "\\".join([*directories, filename])
    if style == "windows_drive":
        drive = draw(st.sampled_from("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
        return f"{drive}:\\" + "\\".join([*directories, filename])
    server = draw(st.from_regex(r"[A-Z][A-Z0-9]{0,7}", fullmatch=True))
    return f"\\\\{server}\\" + "\\".join([*directories, filename])


CHANNEL_STRATEGY = st.one_of(
    NAME_STRATEGY,
    channel_paths(),
    channel_urls(),
    channel_with_subdirs(),
    st.from_regex(r"\*/[a-z0-9]+(?:-[a-z0-9]+)*", fullmatch=True),
).filter(lambda channel: len(channel) <= 128)

@st.composite
def version_globs(draw) -> str:
    parts = [draw(st.one_of(VERSION_COMPONENT_STRATEGY, st.just("*")))]
    for _ in range(draw(st.integers(min_value=0, max_value=3))):
        parts.append(draw(VERSION_SEPARATOR_STRATEGY))
        parts.append(draw(st.one_of(VERSION_COMPONENT_STRATEGY, st.just("*"))))
    if draw(st.booleans()):
        parts.append("_")
    version = "".join(parts)
    if "*" not in version:
        position = draw(st.integers(min_value=0, max_value=len(version)))
        version = f"{version[:position]}*{version[position:]}"
    return version


VERSION_GLOB_STRATEGY = st.one_of(
    st.just("*"),
    version_globs(),
    VERSION_LITERAL_STRATEGY.map(lambda version: f"{version}*"),
    VERSION_LITERAL_STRATEGY.map(lambda version: f"*{version}*"),
    VERSION_LITERAL_STRATEGY.map(lambda version: f"{version}.*"),
).filter(lambda version: len(version) <= MAX_VERSION_LENGTH)

BUILD_GLOB_STRATEGY = st.one_of(
    BUILD_STRATEGY.map(lambda build: f"*{build}"),
    BUILD_STRATEGY.map(lambda build: f"*{build}*"),
    BUILD_STRATEGY.map(lambda build: f"{build}*"),
    st.from_regex(
        r"[a-zA-Z0-9_.+*]{1,16}(?:\|[a-zA-Z0-9_.+*]{1,16}){0,2}",
        fullmatch=True,
    ).filter(lambda build: "*" in build),
).filter(lambda build: len(build) <= MAX_BUILD_LENGTH)


@st.composite
def bracket_versions(draw) -> tuple[str, str]:
    prefix = draw(st.sampled_from(BRACKET_VERSION_PREFIXES))
    version = draw(st.one_of(VERSION_STRATEGY, VERSION_GLOB_STRATEGY))
    raw = f"{prefix}{version}"
    if not draw(st.booleans()):
        return raw, raw
    if draw(st.booleans()):
        raw = f" {raw}"
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return raw, f"{quote}{raw}{quote}"


@st.composite
def boolean_versions(
    draw,
    spaced: bool = False,
    equals_everywhere: bool = False,
    glob: bool = False,
) -> str:
    term_count = draw(st.integers(min_value=2, max_value=5))
    version_strategy = (
        st.one_of(VERSION_STRATEGY, VERSION_GLOB_STRATEGY)
        if glob
        else VERSION_STRATEGY
    )
    terms = []
    for index in range(term_count):
        if equals_everywhere or index == 0:
            operators = LEADING_BOOLEAN_OPERATORS
        else:
            operators = BOOLEAN_OPERATORS
        operator = draw(st.sampled_from(["", *operators]))
        operator_space = ""
        if spaced and operator:
            operator_space = draw(st.sampled_from(["", " "]))
        version = draw(version_strategy)
        terms.append(f"{operator}{operator_space}{version}")
    expression = terms[0]
    for term in terms[1:]:
        separator = draw(st.sampled_from([",", "|"]))
        if spaced and separator == ",":
            before = draw(st.sampled_from(["", " "]))
            after = draw(st.sampled_from(["", " "]))
            expression = f"{expression}{before}{separator}{after}{term}"
        else:
            expression = f"{expression}{separator}{term}"
    return expression


@st.composite
def bracket_channels(draw) -> tuple[str, str]:
    raw = draw(CHANNEL_STRATEGY)
    if not draw(st.booleans()):
        return raw, raw
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return raw, f"{quote}{raw}{quote}"


@st.composite
def bracket_subdirs(draw) -> tuple[str, str]:
    prefix = draw(st.sampled_from(BRACKET_SUBDIR_PREFIXES))
    subdir = draw(SUBDIR_STRATEGY)
    raw = f"{prefix}{subdir}"
    if not draw(st.booleans()):
        return raw, raw
    if draw(st.booleans()):
        raw = f" {raw}"
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return raw, f"{quote}{raw}{quote}"


@st.composite
def bracket_boolean_versions(draw) -> tuple[str, str]:
    raw = draw(
        boolean_versions(
            spaced=draw(st.booleans()),
            equals_everywhere=True,
        )
    )
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return raw, f"{quote}{raw}{quote}"


PACKAGE_NAME_STRATEGY = st.one_of(NAME_STRATEGY, st.just("*"))
PROPERTY_KEY_STRATEGY = st.sampled_from(
    [
        "name",
        "features",
        "track_features",
        "license",
        "license_family",
        "md5",
        "sha256",
    ]
)
PROPERTY_TOKEN_STRATEGY = st.from_regex(r"[A-Za-z0-9_.+*-]{1,12}", fullmatch=True)
PROPERTY_VALUE_STRATEGY = st.one_of(
    PROPERTY_TOKEN_STRATEGY,
    st.from_regex(
        r"[A-Za-z0-9_.+*-]+(?:[ ,][A-Za-z0-9_.+*-]+)+", fullmatch=True
    ),
).filter(lambda value: len(value) <= MAX_PROPERTY_VALUE_LENGTH)


@st.composite
def bracket_property_values(draw) -> tuple[str, str]:
    raw = draw(PROPERTY_VALUE_STRATEGY)
    if re.fullmatch(r"[A-Za-z0-9_.+*-]+", raw) and not draw(st.booleans()):
        return raw, raw
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return raw, f"{quote}{raw}{quote}"


@st.composite
def bracket_properties(
    draw, min_size: int = 1, max_size: int = 4
) -> list[tuple[str, str, str]]:
    keys = draw(
        st.lists(
            PROPERTY_KEY_STRATEGY,
            min_size=min_size,
            max_size=max_size,
            unique=True,
        )
    )
    properties: list[tuple[str, str, str]] = []
    for key in keys:
        raw, rendered = draw(bracket_property_values())
        properties.append((key, raw, rendered))
    return properties


FEATURE_TOKEN_STRATEGY = st.from_regex(r"[A-Za-z0-9_.+-]{1,12}", fullmatch=True)


@st.composite
def feature_property_values(draw) -> tuple[str, str]:
    tokens = draw(st.lists(FEATURE_TOKEN_STRATEGY, min_size=1, max_size=4))
    raw = tokens[0]
    for token in tokens[1:]:
        raw = f"{raw}{draw(st.sampled_from([' ', ',']))}{token}"
    if len(tokens) == 1 and not draw(st.booleans()):
        return raw, raw
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return raw, f"{quote}{raw}{quote}"


LICENSE_VALUE_STRATEGY = st.one_of(
    st.sampled_from(
        [
            "BSD-3-Clause",
            "*gpl*",
            "*v3+",
            "*GPL*",
            "lgpl",
            "LGPL",
        ]
    ),
    st.from_regex(r"[A-Za-z0-9*+.-]{1,32}", fullmatch=True),
)


@st.composite
def license_property_values(draw) -> tuple[str, str]:
    raw = draw(LICENSE_VALUE_STRATEGY)
    if not draw(st.booleans()):
        return raw, raw
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return raw, f"{quote}{raw}{quote}"


@st.composite
def checksum_properties(draw) -> tuple[str, str, str]:
    key = draw(st.sampled_from(["md5", "sha256"]))
    if draw(st.booleans()):
        raw = "*"
    else:
        max_length = 32 if key == "md5" else 64
        length = draw(
            st.one_of(st.integers(min_value=1, max_value=16), st.just(max_length))
        )
        raw = draw(
            st.text(alphabet="0123456789abcdef", min_size=length, max_size=length)
        )
        if draw(st.booleans()):
            raw = raw.upper()
    if draw(st.booleans()):
        quote = draw(st.sampled_from(QUOTE_CHARS))
        return key, raw, f"{quote}{raw}{quote}"
    return key, raw, raw


@st.composite
def bracket_build_numbers(draw) -> tuple[str, str]:
    number = draw(st.integers(min_value=0, max_value=1000))
    operator = draw(st.sampled_from(["", "==", "!=", "<", ">", "<=", ">="]))
    raw = f"{operator}{number}"
    if not operator and not draw(st.booleans()):
        return raw, raw
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return raw, f"{quote}{raw}{quote}"


BUILD_PATTERN_STRATEGY = st.one_of(
    BUILD_STRATEGY,
    BUILD_GLOB_STRATEGY,
    st.from_regex(r"[a-zA-Z0-9_.+]+(?:\*[a-zA-Z0-9_.+]+)+", fullmatch=True),
).filter(lambda build: len(build) <= MAX_BUILD_LENGTH)


@st.composite
def bracket_builds(draw) -> tuple[str, str]:
    raw = draw(BUILD_PATTERN_STRATEGY)
    if draw(st.booleans()):
        raw = f"={raw}"
        quote = draw(st.sampled_from(QUOTE_CHARS))
        return raw, f"{quote}{raw}{quote}"
    if draw(st.booleans()):
        quote = draw(st.sampled_from(QUOTE_CHARS))
        return raw, f"{quote}{raw}{quote}"
    return raw, raw
