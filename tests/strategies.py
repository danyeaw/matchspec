import re

from hypothesis import strategies as st

MAX_NAME_LENGTH = 64
MAX_VERSION_LENGTH = 64
MAX_BUILD_LENGTH = 64
MAX_VERSION_INT = 2**31 - 1

DISTRIBUTABLE_NAME_RE = re.compile(
    r"^(([a-z0-9])|([a-z0-9_](?!_)))[._-]?([a-z0-9]+(\.|-|_|$))*$",
    re.IGNORECASE,
)
VIRTUAL_NAME_RE = re.compile(
    r"^__[a-z0-9][._-]?([a-z0-9]+(\.|-|_|$))*$",
    re.IGNORECASE,
)

NAME_STRATEGY = st.one_of(
    st.from_regex(DISTRIBUTABLE_NAME_RE, fullmatch=True),
    st.from_regex(VIRTUAL_NAME_RE, fullmatch=True),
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


CHANNEL_STRATEGY = st.one_of(
    NAME_STRATEGY,
    channel_paths(),
    channel_urls(),
    channel_with_subdirs(),
    st.from_regex(r"\*/[a-z0-9]+(?:-[a-z0-9]+)*", fullmatch=True),
).filter(lambda channel: len(channel) <= 128)

@st.composite
def version_globs(draw) -> str:
    version = draw(VERSION_LITERAL_STRATEGY)
    position = draw(st.integers(min_value=0, max_value=len(version)))
    return f"{version[:position]}*{version[position:]}"


VERSION_GLOB_STRATEGY = st.one_of(
    st.just("*"),
    version_globs(),
    VERSION_LITERAL_STRATEGY.map(lambda version: f"{version}*"),
    VERSION_LITERAL_STRATEGY.map(lambda version: f"{version}.*"),
).filter(lambda version: len(version) <= MAX_VERSION_LENGTH)

BUILD_GLOB_STRATEGY = st.one_of(
    BUILD_STRATEGY.map(lambda build: f"*{build}"),
    BUILD_STRATEGY.map(lambda build: f"*{build}*"),
    BUILD_STRATEGY.map(lambda build: f"{build}*"),
).filter(lambda build: len(build) <= MAX_BUILD_LENGTH)


@st.composite
def bracket_versions(draw) -> tuple[str, str]:
    prefix = draw(st.sampled_from(BRACKET_VERSION_PREFIXES))
    version = draw(VERSION_STRATEGY)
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
) -> str:
    term_count = draw(st.integers(min_value=2, max_value=5))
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
        version = draw(VERSION_STRATEGY)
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
