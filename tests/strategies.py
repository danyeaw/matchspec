import ast
import ipaddress
import re
from urllib.parse import quote

from hypothesis import strategies as st

MAX_NAME_LENGTH = 64
MAX_VERSION_LENGTH = 64
MAX_BUILD_LENGTH = 64
MAX_PROPERTY_VALUE_LENGTH = 64
MAX_VERSION_INT = 2**31 - 1
MAX_CHANNEL_COMPONENT_LENGTH = 128
MAX_LABEL_LENGTH = 128
MAX_SUBDIR_LENGTH = 32
ARTIFACT_EXTENSIONS = (".conda", ".tar.bz2", ".whl")

DISTRIBUTABLE_NAME_RE = re.compile(
    r"^(([a-z0-9])|([a-z0-9_](?!_)))[._-]?([a-z0-9]+(\.|-|_|$))*$",
    re.IGNORECASE,
)
VIRTUAL_NAME_RE = re.compile(
    r"^__[a-z0-9][._-]?([a-z0-9]+(\.|-|_|$))*$",
    re.IGNORECASE,
)
CHANNEL_PATH_COMPONENT_RE = re.compile(r"^[a-z0-9_][a-z0-9_.-]*$")
LABEL_NAME_RE = re.compile(r"^[a-zA-Z][0-9a-zA-Z_\-\./]*$")

DISTRIBUTABLE_BASE_STRATEGY = st.from_regex(DISTRIBUTABLE_NAME_RE, fullmatch=True)
_BASE_NAME_STRATEGY = st.one_of(
    DISTRIBUTABLE_BASE_STRATEGY,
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
PACKAGE_NAME_CORE_STRATEGY = NAME_STRATEGY.filter(
    lambda name: not name.endswith(ARTIFACT_EXTENSIONS)
)
DISTRIBUTABLE_ARTIFACT_NAME_STRATEGY = st.one_of(
    DISTRIBUTABLE_BASE_STRATEGY,
    DISTRIBUTABLE_BASE_STRATEGY.map(lambda name: f"{name}*"),
    DISTRIBUTABLE_BASE_STRATEGY.map(lambda name: f"*{name}"),
    DISTRIBUTABLE_BASE_STRATEGY.map(lambda name: f"*{name}*"),
    DISTRIBUTABLE_BASE_STRATEGY.map(lambda name: f"*-{name}"),
    DISTRIBUTABLE_BASE_STRATEGY.map(lambda name: f"{name}-*"),
).filter(lambda name: len(name) <= MAX_NAME_LENGTH)

TRAILING_SPACES_STRATEGY = st.text(alphabet=" \t\r\n", max_size=8)
COMMENT_STRATEGY = st.text(alphabet="abcXYZ \t\r\n", max_size=20)

VERSION_PREFIXES = [" ", "=", "==", "!=", "~=", "<=", ">=", "<", ">"]
SPACED_OPERATORS = ["=", "==", "!=", "~=", "<", ">", "<=", ">="]
BOOLEAN_OPERATORS = ["==", "!=", "~=", "<", ">", "<=", ">="]
LEADING_BOOLEAN_OPERATORS = ["=", *BOOLEAN_OPERATORS]
BRACKET_VERSION_PREFIXES = ["", "=", "==", "!=", "~=", "<", ">", "<=", ">="]
GLOB_FORBIDDEN_OPERATORS = ("~=", "<", "<=", ">", ">=")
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
VERSION_STRATEGY = VERSION_LITERAL_STRATEGY

BUILD_STRATEGY = st.one_of(
    st.sampled_from(["4", "py39h456789a_0"]),
    st.from_regex(r"[a-zA-Z0-9_.+]+", fullmatch=True),
).filter(lambda build: len(build) <= MAX_BUILD_LENGTH)

SUBDIR_STRATEGY = st.from_regex(
    r"[a-z0-9]+(?:-[a-z0-9]+)*", fullmatch=True
).filter(lambda subdir: len(subdir) <= MAX_SUBDIR_LENGTH)
KNOWN_SUBDIRS = (
    "noarch",
    "emscripten-wasm32",
    "wasi-wasm32",
    "freebsd-64",
    "linux-32",
    "linux-64",
    "linux-aarch64",
    "linux-armv6l",
    "linux-armv7l",
    "linux-ppc64",
    "linux-ppc64le",
    "linux-riscv64",
    "linux-s390x",
    "osx-64",
    "osx-arm64",
    "win-32",
    "win-64",
    "win-arm64",
    "zos-z",
)
KNOWN_SUBDIR_STRATEGY = st.sampled_from(KNOWN_SUBDIRS)
BRACKET_SUBDIR_PREFIXES = ["", "="]


CHANNEL_COMPONENT_STRATEGY = st.from_regex(
    r"[a-z0-9_][a-z0-9_.-]*", fullmatch=True
).filter(lambda component: len(component) <= MAX_CHANNEL_COMPONENT_LENGTH)


@st.composite
def channel_paths(draw) -> str:
    segments = draw(st.lists(CHANNEL_COMPONENT_STRATEGY, min_size=1, max_size=4))
    return "/".join(segments)


@st.composite
def channel_urls(draw) -> str:
    host = draw(NAME_STRATEGY)
    path = draw(channel_paths())
    trailing = draw(st.sampled_from(["", "/"]))
    return f"https://{host}.example.com/{path}{trailing}"


@st.composite
def file_channel_urls(draw) -> str:
    path = draw(channel_paths())
    trailing = draw(st.sampled_from(["", "/"]))
    return f"file:///{path}{trailing}"


CHANNEL_BASE_STRATEGY = st.one_of(CHANNEL_COMPONENT_STRATEGY, channel_paths())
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
    name = draw(DISTRIBUTABLE_ARTIFACT_NAME_STRATEGY)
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
).filter(lambda segment: segment.strip() == segment)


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
        url_directories = [quote(segment) for segment in directories]
        return "file:///" + "/".join([*url_directories, filename])
    if style == "windows_relative":
        return "\\".join([*directories, filename])
    if style == "windows_drive":
        drive = draw(st.sampled_from("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
        return f"{drive}:\\" + "\\".join([*directories, filename])
    server = draw(st.from_regex(r"[A-Z][A-Z0-9]{0,7}", fullmatch=True))
    return f"\\\\{server}\\" + "\\".join([*directories, filename])


CHANNEL_STRATEGY = st.one_of(
    CHANNEL_COMPONENT_STRATEGY,
    channel_paths(),
    channel_urls(),
    file_channel_urls(),
    channel_with_subdirs(),
    st.from_regex(r"\*/[a-z0-9]+(?:-[a-z0-9]+)*", fullmatch=True),
).filter(lambda channel: len(channel) <= 128)
NAMESPACE_STRATEGY = st.from_regex(r"[A-Za-z0-9_.+-]{1,8}", fullmatch=True)


@st.composite
def ported_channel_urls(draw) -> str:
    host = draw(NAME_STRATEGY)
    port = draw(
        st.one_of(
            st.none(),
            st.integers(min_value=1, max_value=65535).map(str),
        )
    )
    path = draw(channel_paths())
    trailing = draw(st.sampled_from(["", "/"]))
    port_part = "" if port is None else f":{port}"
    return f"https://{host}.example.com{port_part}/{path}{trailing}"


@st.composite
def authority_channel_urls(draw) -> str:
    authority = draw(url_authorities())
    trailing = draw(st.sampled_from(["", "/"]))
    return f"https://{authority}/{draw(channel_paths())}{trailing}"


USERINFO_STRATEGY = st.from_regex(
    r"(?:[A-Za-z0-9._~!$&'()*+,;=:-]|%[0-9A-Fa-f]{2}){0,12}", fullmatch=True
)
REG_NAME_STRATEGY = st.from_regex(
    r"(?:[A-Za-z0-9._~!$&'()*+,;=*-]|%[0-9A-Fa-f]{2}){1,16}", fullmatch=True
)
IPVFUTURE_STRATEGY = st.from_regex(
    r"[Vv][0-9A-Fa-f]{1,4}[.][A-Za-z0-9._~!$&'()*+,;=:-]{1,12}", fullmatch=True
)
IPV6_GROUP_STRATEGY = st.one_of(
    st.just(0),
    st.integers(min_value=0, max_value=0xFFFF),
)
LOWER_WORD_STRATEGY = st.from_regex(r"[a-z]{1,4}", fullmatch=True)


@st.composite
def ipv6_groups(draw) -> list[int]:
    return draw(st.lists(IPV6_GROUP_STRATEGY, min_size=8, max_size=8))


@st.composite
def ipv6_literals(draw) -> str:
    groups = draw(ipv6_groups())
    kind = draw(st.sampled_from(["compressed", "exploded", "embedded_ipv4"]))
    if kind == "embedded_ipv4":
        ipv4 = ipaddress.IPv4Address(draw(st.integers(min_value=0, max_value=2**32 - 1)))
        return ":".join(f"{group:x}" for group in groups[:6]) + f":{ipv4}"
    address = ipaddress.IPv6Address(int("".join(f"{group:04x}" for group in groups), 16))
    return address.compressed if kind == "compressed" else address.exploded


IP_LITERAL_STRATEGY = st.one_of(ipv6_literals(), IPVFUTURE_STRATEGY).map(
    lambda literal: f"[{literal}]"
)


@st.composite
def url_authorities(draw) -> str:
    authority = draw(st.one_of(REG_NAME_STRATEGY, IP_LITERAL_STRATEGY))
    if draw(st.booleans()):
        authority = f"{draw(USERINFO_STRATEGY)}@{authority}"
    port = draw(
        st.one_of(
            st.none(),
            st.just(""),
            st.integers(min_value=0, max_value=65535).map(str),
        )
    )
    if port is not None:
        authority = f"{authority}:{port}"
    return authority


@st.composite
def malformed_authority_url_channels(draw) -> str:
    kind = draw(
        st.sampled_from(
            [
                "ipv6_too_many_groups",
                "ipv6_double_compression",
                "ipv6_long_group",
                "ipv4_bracketed",
                "unclosed_bracket",
                "ipvfuture_empty_body",
                "invalid_percent",
                "double_at",
                "non_digit_port",
                "query",
            ]
        )
    )
    hex_groups = [f"{group:04x}" for group in draw(ipv6_groups())]
    path = draw(channel_paths())
    if kind == "ipv6_too_many_groups":
        return f"https://[{':'.join(hex_groups)}:0]/{path}"
    if kind == "ipv6_double_compression":
        return f"https://[{':'.join(hex_groups[:4])}::{':'.join(hex_groups[4:])}]/{path}"
    if kind == "ipv6_long_group":
        long_group = draw(st.integers(min_value=0x10000, max_value=0xFFFFF))
        return f"https://[{':'.join(hex_groups[:7])}:{long_group:x}]/{path}"
    if kind == "ipv4_bracketed":
        ipv4 = ipaddress.IPv4Address(draw(st.integers(min_value=0, max_value=2**32 - 1)))
        return f"https://[{ipv4}]/{path}"
    if kind == "unclosed_bracket":
        return f"https://[{':'.join(hex_groups)}/{path}"
    if kind == "ipvfuture_empty_body":
        literal = draw(st.from_regex(r"[Vv][0-9A-Fa-f]{1,4}[.]?", fullmatch=True))
        return f"https://[{literal}]/{path}"
    host = draw(REG_NAME_STRATEGY)
    if kind == "invalid_percent":
        return f"https://{host}%{draw(st.from_regex(r'[g-z]{2}', fullmatch=True))}/{path}"
    if kind == "double_at":
        return f"https://{draw(USERINFO_STRATEGY)}@@{host}/{path}"
    if kind == "non_digit_port":
        return f"https://{host}:x{draw(LOWER_WORD_STRATEGY)}/{path}"
    return f"https://{host}/{path}?{draw(LOWER_WORD_STRATEGY)}"


@st.composite
def invalid_url_channel_paths(draw) -> str:
    component = draw(
        st.one_of(
            st.from_regex(r"[a-z0-9_]{0,4}[A-Z+~@$&!=(),;'][a-z0-9_.-]{0,4}", fullmatch=True),
            st.from_regex(r"[a-z0-9_]{0,3}%[0-9A-Fa-f]{2}[a-z0-9_.-]{0,3}", fullmatch=True),
        )
    )
    return f"https://{draw(NAME_STRATEGY)}.example.com/{component}"


FILE_PATH_SEGMENT_STRATEGY = st.one_of(
    CHANNEL_COMPONENT_STRATEGY,
    st.from_regex(r"[A-Za-z0-9_.-]{0,3}%[0-9A-Fa-f]{2}[A-Za-z0-9_.-]{0,3}", fullmatch=True),
    st.from_regex(r"[A-Za-z0-9_.~!$&'()*+,;=-]{1,12}", fullmatch=True),
).filter(lambda segment: segment != "label")


@st.composite
def file_url_channels(draw) -> str:
    scheme = draw(st.sampled_from(["file", "FILE", "File"]))
    drive = draw(st.sampled_from(["", "C:/"]))
    segments = draw(st.lists(FILE_PATH_SEGMENT_STRATEGY, min_size=1, max_size=4))
    trailing = draw(st.sampled_from(["", "/"]))
    return f"{scheme}:///{drive}{'/'.join(segments)}{trailing}"


@st.composite
def bracket_file_channels(draw) -> tuple[str, str]:
    raw = draw(file_url_channels())
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return raw, _quote_string(raw, quote)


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
    VERSION_LITERAL_STRATEGY.filter(lambda version: not version.endswith("_")).map(
        lambda version: f"{version}.*"
    ),
).filter(lambda version: len(version) <= MAX_VERSION_LENGTH)

ASSIGNMENT_OPERATORS = ["", "=", "==", "!=", "~=", "<", ">", "<=", ">="]


@st.composite
def regex_version_operands(draw) -> str:
    content = draw(
        st.text(
            alphabet="0123456789abc.,|()[]+-",
            min_size=1,
            max_size=8,
        )
    )
    return f"^{content}$"


@st.composite
def specs_with_advanced_regex_versions(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    literal = draw(VERSION_LITERAL_STRATEGY)
    kind = draw(
        st.sampled_from(
            [
                "lookahead",
                "negative_lookahead",
                "lookbehind",
                "negative_lookbehind",
                "backreference",
            ]
        )
    )
    if kind == "lookahead":
        expression = f"^(?={literal})$"
    elif kind == "negative_lookahead":
        expression = f"^(?!{literal})$"
    elif kind == "lookbehind":
        expression = f"^(?<={literal})$"
    elif kind == "negative_lookbehind":
        expression = f"^(?<!{literal})$"
    else:
        expression = r"^(a)\1$"
    if draw(st.booleans()):
        return f"{name} {expression}"
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return f"{name}[version={_quote_string(expression, quote)}]"


@st.composite
def version_clauses(draw) -> str:
    operator = draw(st.sampled_from(ASSIGNMENT_OPERATORS))
    if operator in GLOB_FORBIDDEN_OPERATORS:
        operand = draw(st.one_of(VERSION_STRATEGY, regex_version_operands()))
    else:
        operand = draw(
            st.one_of(
                VERSION_STRATEGY,
                VERSION_GLOB_STRATEGY,
                st.just("*"),
                regex_version_operands(),
            )
        )
    spacer = draw(st.sampled_from(["", " "])) if operator else ""
    return f"{operator}{spacer}{operand}"


@st.composite
def structured_version_expressions(draw, depth: int = 2) -> str:
    if depth <= 0 or draw(st.booleans()):
        return draw(version_clauses())
    kind = draw(st.sampled_from(["group", "and", "or"]))
    if kind == "group":
        inner = draw(structured_version_expressions(depth=depth - 1))
        before = draw(st.sampled_from(["", " "]))
        after = draw(st.sampled_from(["", " "]))
        return f"({before}{inner}{after})"
    left = draw(structured_version_expressions(depth=depth - 1))
    right = draw(structured_version_expressions(depth=depth - 1))
    separator = "," if kind == "and" else "|"
    before = draw(st.sampled_from(["", " "]))
    after = draw(st.sampled_from(["", " "]))
    return f"{left}{before}{separator}{after}{right}"

BUILD_GLOB_STRATEGY = st.one_of(
    BUILD_STRATEGY.map(lambda build: f"*{build}"),
    BUILD_STRATEGY.map(lambda build: f"*{build}*"),
    BUILD_STRATEGY.map(lambda build: f"{build}*"),
    st.from_regex(
        r"[a-zA-Z0-9_.+*]{1,48}",
        fullmatch=True,
    ).filter(lambda build: "*" in build and "**" not in build),
).filter(lambda build: len(build) <= MAX_BUILD_LENGTH and "**" not in build)


@st.composite
def bracket_versions(draw) -> tuple[str, str]:
    prefix = draw(st.sampled_from(BRACKET_VERSION_PREFIXES))
    version_strategy = (
        VERSION_STRATEGY
        if prefix in GLOB_FORBIDDEN_OPERATORS
        else st.one_of(VERSION_STRATEGY, VERSION_GLOB_STRATEGY)
    )
    version = draw(version_strategy)
    raw = f"{prefix}{version}"
    if not prefix and not draw(st.booleans()):
        return raw, raw
    if draw(st.booleans()):
        raw = f" {raw}"
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return raw, f"{quote}{raw}{quote}"


@st.composite
def unquoted_angle_bracket_versions(draw) -> tuple[str, str]:
    prefix = draw(st.sampled_from(["<", ">"]))
    version = draw(VERSION_STRATEGY)
    raw = f"{prefix}{version}"
    return raw, raw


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
        version = draw(
            VERSION_STRATEGY if operator in GLOB_FORBIDDEN_OPERATORS else version_strategy
        )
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
    if not prefix and not draw(st.booleans()):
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


PACKAGE_NAME_STRATEGY = st.one_of(PACKAGE_NAME_CORE_STRATEGY, st.just("*"))
PROPERTY_KEY_STRATEGY = st.sampled_from(
    [
        "name",
        "features",
        "track_features",
        "license",
        "license_family",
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
def unquoted_hash_colon_property_values(draw) -> tuple[str, str]:
    first = draw(st.from_regex(r"[A-Za-z0-9_.*]+", fullmatch=True))
    special = draw(st.sampled_from(["#", "::"]))
    second = draw(st.from_regex(r"[A-Za-z0-9_.*#:]*", fullmatch=True))
    raw = f"{first}{special}{second}"
    return raw, raw


PYTHON_ESCAPE_TOKENS = [
    "a",
    "b",
    "0",
    " ",
    "[",
    "]",
    ",",
    "=",
    "\\n",
    "\\\n",
    "\\t",
    "\\x41",
    "\\u0041",
    "\\\\",
    "\\'",
    "\\\"",
]


@st.composite
def python_escaped_property_values(draw) -> tuple[str, str]:
    quote = draw(st.sampled_from(QUOTE_CHARS))
    tokens = draw(st.lists(st.sampled_from(PYTHON_ESCAPE_TOKENS), max_size=8))
    inner = "".join(tokens)
    rendered = f"{quote}{inner}{quote}"
    return ast.literal_eval(rendered), rendered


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
).filter(lambda build: len(build) <= MAX_BUILD_LENGTH and "**" not in build)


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


EXTRA_NAME_STRATEGY = st.from_regex(r"[a-z0-9_.+-]{1,64}", fullmatch=True)
FLAG_ENTRY_STRATEGY = st.from_regex(
    r"[a-z0-9_*]+(?::[a-z0-9_*]+)?", fullmatch=True
)
FLOW_PADDING_STRATEGY = st.sampled_from(["", " ", "  ", "\t"])


def _quote_string(raw: str, quote: str) -> str:
    inner = raw.replace("\\", "\\\\").replace(quote, f"\\{quote}")
    return f"{quote}{inner}{quote}"


@st.composite
def flow_strings(draw, entries_strategy) -> tuple[list[str] | str, str]:
    entries = draw(st.lists(entries_strategy, max_size=4))
    if len(entries) == 1 and draw(st.booleans()):
        raw = entries[0]
        if draw(st.booleans()):
            rendered = raw
        else:
            quote = draw(st.sampled_from(QUOTE_CHARS))
            rendered = f"{quote}{raw}{quote}"
        rendered = (
            f"{draw(FLOW_PADDING_STRATEGY)}{rendered}{draw(FLOW_PADDING_STRATEGY)}"
        )
        return raw, rendered
    rendered_items: list[str] = []
    for entry in entries:
        rendered = entry
        if draw(st.booleans()):
            quote = draw(st.sampled_from(QUOTE_CHARS))
            rendered = _quote_string(entry, quote)
        rendered_items.append(
            f"{draw(FLOW_PADDING_STRATEGY)}{rendered}{draw(FLOW_PADDING_STRATEGY)}"
        )
    separator = draw(st.sampled_from([",", ", ", " , ", " ,\t"]))
    trailing = draw(st.sampled_from(["", ",", ", ", " ,", ",\t"])) if entries else ""
    return entries, f"[{separator.join(rendered_items)}{trailing}]"


@st.composite
def bracket_extras(draw) -> tuple[list[str] | str, str]:
    return draw(flow_strings(EXTRA_NAME_STRATEGY))


@st.composite
def bracket_flags(draw) -> tuple[list[str] | str, str]:
    return draw(flow_strings(FLAG_ENTRY_STRATEGY))


@st.composite
def when_sub_specs(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    kind = draw(st.sampled_from(["name", "version", "property"]))
    if kind == "name":
        return name
    if kind == "version":
        operator = draw(st.sampled_from(ASSIGNMENT_OPERATORS[1:]))
        return f"{name}{operator}{draw(VERSION_STRATEGY)}"
    _, rendered = draw(bracket_property_values())
    return f"{name}[{draw(PROPERTY_KEY_STRATEGY)}={rendered}]"


@st.composite
def when_expressions(draw, depth: int = 2) -> str:
    if depth <= 0 or draw(st.booleans()):
        return draw(when_sub_specs())
    kind = draw(st.sampled_from(["and", "or", "group"]))
    if kind == "group":
        return f"({draw(when_expressions(depth=depth - 1))})"
    left = draw(when_expressions(depth=depth - 1))
    right = draw(when_expressions(depth=depth - 1))
    operator = " and " if kind == "and" else " or "
    return f"{left}{operator}{right}"


@st.composite
def bracket_when(draw) -> tuple[str, str]:
    expression = draw(when_expressions())
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return expression, _quote_string(expression, quote)


CEP_RECORD_PROPERTY_KEYS = (
    "schema_version",
    "noarch",
    "timestamp",
    "python_site_packages_path",
    "arch",
    "platform",
    "preferred_env",
    "size",
    "legacy_bz2_md5",
    "legacy_bz2_size",
    "indexed_timestamp",
    "attestations_sha256",
)
KNOWN_PROPERTY_KEYS = (
    "name",
    "version",
    "build",
    "build_number",
    "channel",
    "subdir",
    "fn",
    "url",
    "features",
    "track_features",
    "license",
    "license_family",
    "md5",
    "sha256",
    "when",
    "extras",
    "flags",
    *CEP_RECORD_PROPERTY_KEYS,
)
KNOWN_PROPERTY_KEY_STRATEGY = st.sampled_from(KNOWN_PROPERTY_KEYS)
INVALID_NAME_PREFIX_STRATEGY = st.one_of(
    st.sampled_from(["!", "@", "?", "^", "{", "}", "+", "%", "&", ";", ":"]),
    st.characters(
        min_codepoint=128,
        whitelist_categories=("Lu", "Ll", "Lt", "Lm", "Lo", "Nd", "Nl", "No"),
    ),
)
NON_ASCII_CHARACTER_STRATEGY = st.characters(
    min_codepoint=128,
    blacklist_categories=("Cc", "Cs", "Zs", "Zl", "Zp"),
)
NON_ASCII_LETTER_STRATEGY = st.characters(
    min_codepoint=128,
    whitelist_categories=("Lu", "Ll", "Lt", "Lm", "Lo"),
)
NON_DIGIT_EPOCH_STRATEGY = st.one_of(
    st.from_regex(r"[A-Za-z]{1,4}", fullmatch=True),
    st.lists(NON_ASCII_LETTER_STRATEGY, min_size=1, max_size=4).map("".join),
)
UNKNOWN_PROPERTY_KEY_STRATEGY = st.one_of(
    # List/dict record fields such as provides_features are not matchable.
    st.sampled_from(["invalid", "sha512", "provides", "provides_features"]),
    PROPERTY_TOKEN_STRATEGY.map(lambda token: f"unknown_{token}"),
)


@st.composite
def invalid_name_prefixes(draw) -> str:
    prefix = draw(INVALID_NAME_PREFIX_STRATEGY)
    return f"{prefix}{draw(NAME_STRATEGY)}"


@st.composite
def versions_with_non_ascii(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_LITERAL_STRATEGY)
    character = draw(NON_ASCII_CHARACTER_STRATEGY)
    position = draw(st.integers(min_value=0, max_value=len(version)))
    return f"{name}={version[:position]}{character}{version[position:]}"


@st.composite
def versions_with_disallowed_characters(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_LITERAL_STRATEGY)
    character = draw(st.sampled_from(["@", "%", "{", "}", "?", "&", ";"]))
    position = draw(st.integers(min_value=0, max_value=len(version)))
    return f"{name}={version[:position]}{character}{version[position:]}"


@st.composite
def versions_with_malformed_epoch(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_LITERAL_STRATEGY)
    if draw(st.booleans()):
        return f"{name}=!{version}"
    epoch = draw(NON_DIGIT_EPOCH_STRATEGY)
    return f"{name}={epoch}!{version}"


@st.composite
def versions_starting_with_dash(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    if draw(st.booleans()):
        version = draw(VERSION_LITERAL_STRATEGY)
    else:
        version = draw(VERSION_GLOB_STRATEGY)
    return f"{name}=-{version}"


@st.composite
def versions_containing_tilde(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_LITERAL_STRATEGY)
    position = draw(st.integers(min_value=0, max_value=len(version)))
    return f"{name}={version[:position]}~{version[position:]}"


@st.composite
def specs_with_empty_version_operand(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    operator = draw(st.sampled_from(BOOLEAN_OPERATORS))
    return f"{name}{operator}"


@st.composite
def specs_with_compatible_release_glob(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_GLOB_STRATEGY)
    return f"{name}~={version}"


@st.composite
def specs_with_ordered_operator_globs(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    operator = draw(st.sampled_from(["<", "<=", ">", ">="]))
    version = draw(VERSION_GLOB_STRATEGY)
    return f"{name}{operator}{version}"


@st.composite
def specs_with_embedded_comparison(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    term_count = draw(st.integers(min_value=1, max_value=3))
    bad_index = draw(st.integers(min_value=0, max_value=term_count - 1))
    terms: list[str] = []
    for index in range(term_count):
        if index == bad_index:
            leading = draw(st.sampled_from(["", *LEADING_BOOLEAN_OPERATORS]))
            first = draw(VERSION_LITERAL_STRATEGY)
            operator = draw(st.sampled_from(BOOLEAN_OPERATORS))
            second = draw(VERSION_LITERAL_STRATEGY)
            terms.append(f"{leading}{first}{operator}{second}")
        else:
            operators = (
                ["", *LEADING_BOOLEAN_OPERATORS]
                if index == 0
                else ["", *BOOLEAN_OPERATORS]
            )
            operator = draw(st.sampled_from(operators))
            version = draw(VERSION_LITERAL_STRATEGY)
            terms.append(f"{operator}{version}")
    expression = terms[0]
    for term in terms[1:]:
        expression = f"{expression}{draw(st.sampled_from([',', '|']))}{term}"
    return f"{name} {expression}"


@st.composite
def specs_with_unbalanced_parentheses(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_LITERAL_STRATEGY)
    parenthesis = draw(st.sampled_from(["(", ")"]))
    position = draw(st.integers(min_value=0, max_value=len(version)))
    return f"{name}={version[:position]}{parenthesis}{version[position:]}"


@st.composite
def specs_with_empty_build(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    prefix = draw(st.sampled_from(VERSION_PREFIXES))
    version = draw(VERSION_STRATEGY)
    return f"{name}{prefix}{version}="


@st.composite
def specs_with_mixed_separators(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_STRATEGY)
    build = draw(BUILD_STRATEGY)
    kind = draw(
        st.sampled_from(
            [
                "equals_version_space_build",
                "space_version_equals_build",
                "space_version_space_equals_build",
                "space_operator_equals_build",
                "operator_space_equals_build",
            ]
        )
    )
    if kind == "equals_version_space_build":
        return f"{name}={version} {build}"
    if kind == "space_version_equals_build":
        return f"{name} {version}={build}"
    if kind == "space_version_space_equals_build":
        return f"{name} {version} ={build}"
    if kind == "operator_space_equals_build":
        operator = draw(st.sampled_from(BOOLEAN_OPERATORS))
        return f"{name}{operator}{version} ={build}"
    operator = draw(st.sampled_from(["=", *BOOLEAN_OPERATORS]))
    return f"{name} {operator}{version}={build}"


@st.composite
def specs_with_tilde_build(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_STRATEGY)
    build = draw(BUILD_STRATEGY)
    position = draw(st.integers(min_value=0, max_value=len(build)))
    tilde_build = f"{build[:position]}~{build[position:]}"
    separator = draw(st.sampled_from([" ", "="]))
    return f"{name}={version}{separator}{tilde_build}"


@st.composite
def specs_with_operator_prefixed_build(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_STRATEGY)
    build = draw(BUILD_STRATEGY)
    operator = draw(st.sampled_from(BOOLEAN_OPERATORS))
    separator = draw(st.sampled_from([" ", "="]))
    return f"{name}={version}{separator}{operator}{build}"


@st.composite
def specs_with_quoted_positional_build(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_STRATEGY)
    build = draw(BUILD_STRATEGY)
    quote = draw(st.sampled_from(QUOTE_CHARS))
    kind = draw(st.sampled_from(["spaced", "equals", "operator", "concatenated"]))
    if kind == "spaced":
        return f"{name} {version} {quote}{build}{quote}"
    if kind == "equals":
        return f"{name}={version}={quote}{build}{quote}"
    if kind == "operator":
        operator = draw(st.sampled_from(BOOLEAN_OPERATORS))
        return f"{name}{operator}{version} {quote}{build}{quote}"
    other = draw(PROPERTY_TOKEN_STRATEGY)
    return f"{name} {version} {build}{quote}{other}{quote}"


@st.composite
def specs_with_invalid_channel(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    kind = draw(st.sampled_from(["long_component", "long_label", "template"]))
    if kind == "long_component":
        length = draw(
            st.integers(min_value=MAX_CHANNEL_COMPONENT_LENGTH + 1, max_value=160)
        )
        return f"{'c' * length}::{name}"
    if kind == "long_label":
        length = draw(st.integers(min_value=MAX_LABEL_LENGTH + 1, max_value=160))
        return f"conda-forge/label/{'l' * length}::{name}"
    template = draw(
        st.sampled_from(
            [
                "::{name}",
                "Conda-forge::{name}",
                ".conda-forge::{name}",
                "-conda-forge::{name}",
                "conda@forge::{name}",
                "conda-forge/label/1dev::{name}",
                "conda-forge/label/Dev@::{name}",
                "https://example.com/Upper/path::{name}",
                "{name}[channel=Conda-forge]",
            ]
        )
    )
    return template.format(name=name)


@st.composite
def specs_with_too_long_name(draw) -> str:
    length = draw(st.integers(min_value=MAX_NAME_LENGTH + 1, max_value=96))
    name = "a" * length
    if draw(st.booleans()):
        return f"{name} 1.0"
    return name


@st.composite
def specs_with_too_long_build(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_STRATEGY)
    length = draw(st.integers(min_value=MAX_BUILD_LENGTH + 1, max_value=96))
    build = "b" * length
    if draw(st.booleans()):
        return f"{name}={version}={build}"
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return f"{name}[build={quote}{build}{quote}]"


@st.composite
def specs_with_too_long_version(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = "1." * draw(st.integers(min_value=32, max_value=40)) + "0"
    if draw(st.booleans()):
        return f"{name}={version}"
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return f"{name}[version={quote}{version}{quote}]"


@st.composite
def versions_with_digit_run_overflow(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    overflow = draw(st.integers(min_value=MAX_VERSION_INT + 1, max_value=10**12))
    suffix = draw(st.sampled_from(["", ".0", "+local", "!1.0"]))
    if draw(st.booleans()):
        return f"{name}={overflow}{suffix}"
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return f"{name}[version={quote}={overflow}{suffix}{quote}]"


@st.composite
def versions_with_empty_segments(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(st.sampled_from(["1..2", "1._2", "1_.2", "1__2", ".1", "_1"]))
    if draw(st.booleans()):
        return f"{name}={version}"
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return f"{name}[version={quote}{version}{quote}]"


@st.composite
def specs_with_channel_whitespace(draw) -> str:
    channel = draw(CHANNEL_BASE_STRATEGY)
    package = draw(PACKAGE_NAME_STRATEGY)
    whitespace = draw(st.text(alphabet=" \t\r\n", min_size=1, max_size=4))
    return f"{channel}::{whitespace}{package}"


@st.composite
def specs_with_namespace_whitespace(draw) -> str:
    channel = draw(CHANNEL_STRATEGY)
    namespace = draw(NAMESPACE_STRATEGY)
    package = draw(PACKAGE_NAME_STRATEGY)
    whitespace = draw(st.text(alphabet=" \t\r\n", min_size=1, max_size=4))
    if draw(st.booleans()):
        return f"{channel}:{namespace}:{whitespace}{package}"
    return f":{namespace}:{whitespace}{package}"


@st.composite
def specs_with_invalid_structured_version(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    literal = draw(VERSION_LITERAL_STRATEGY)
    kind = draw(
        st.sampled_from(
            [
                "empty_group",
                "nested_mismatch",
                "operator_only_after",
                "operator_only_before",
                "double_operator",
            ]
        )
    )
    if kind == "empty_group":
        inner = draw(
            st.sampled_from(
                ["", " ", f"{literal},", f",{literal}", f"{literal}|", f"|{literal}"]
            )
        )
        return f"{name}=({inner})"
    if kind == "nested_mismatch":
        wrapped = draw(st.sampled_from([f"({literal}", f"(({literal})", f"({literal}))"]))
        return f"{name}={wrapped}"
    if kind == "operator_only_after":
        separator = draw(st.sampled_from([",", "|"]))
        operator = draw(st.sampled_from([*BOOLEAN_OPERATORS, "="]))
        return f"{name} {literal}{separator}{operator}"
    if kind == "operator_only_before":
        separator = draw(st.sampled_from([",", "|"]))
        operator = draw(st.sampled_from([*BOOLEAN_OPERATORS, "="]))
        return f"{name} {operator}{separator}{literal}"
    first = draw(st.sampled_from(["==", "!=", "~=", "<=", ">="]))
    second = draw(st.sampled_from([*BOOLEAN_OPERATORS, "="]))
    spacer = draw(st.sampled_from(["", " "]))
    return f"{name} {first}{spacer}{second}{literal}"


@st.composite
def specs_with_stray_closing_bracket(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_LITERAL_STRATEGY)
    build = draw(BUILD_STRATEGY)
    kind = draw(st.sampled_from(["version", "spaced_build", "equals_build"]))
    if kind == "version":
        prefix = draw(st.sampled_from(VERSION_PREFIXES))
        return f"{name}{prefix}{version}]"
    if kind == "spaced_build":
        return f"{name} {version} {build}]"
    return f"{name}={version}={build}]"


@st.composite
def specs_with_invalid_bracket_syntax(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    token = draw(PROPERTY_TOKEN_STRATEGY)
    other = draw(PROPERTY_TOKEN_STRATEGY)
    key = draw(
        st.sampled_from(["license", "features", "track_features", "license_family"])
    )
    kind = draw(
        st.sampled_from(
            [
                "raw_newline",
                "invalid_escape",
                "unquoted_equals",
                "unquoted_open_bracket",
                "leading_comma",
                "trailing_comma",
                "consecutive_comma",
                "concatenated_quote",
            ]
        )
    )
    if kind == "raw_newline":
        quote = draw(st.sampled_from(QUOTE_CHARS))
        newline = draw(st.sampled_from(["\n", "\r"]))
        return f"{name}{before}[{key}={quote}{token}{newline}{other}{quote}]"
    if kind == "invalid_escape":
        quote = draw(st.sampled_from(QUOTE_CHARS))
        return f"{name}{before}[{key}={quote}{token}\\x{quote}]"
    if kind == "unquoted_equals":
        return f"{name}{before}[{key}={token}={other}]"
    if kind == "unquoted_open_bracket":
        return f"{name}{before}[{key}={token}[{other}]"
    if kind == "leading_comma":
        separator = draw(st.sampled_from([",", " ,", "\t,"]))
        return f"{name}{before}[{separator}{key}={token}]"
    if kind == "trailing_comma":
        separator = draw(st.sampled_from([",", ", ", " ,", ",\t"]))
        return f"{name}{before}[{key}={token}{separator}]"
    if kind == "concatenated_quote":
        quote = draw(st.sampled_from(QUOTE_CHARS))
        if draw(st.booleans()):
            return f"{name}{before}[{key}={quote}{token}{quote}{other}]"
        return f"{name}{before}[{key}={token}{quote}{other}{quote}]"
    separator = draw(st.sampled_from([",,", ", ,", ",, ", " , , "]))
    return f"{name}{before}[{key}={token}{separator}build_number={other}]"


@st.composite
def specs_with_unknown_property_key(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    key = draw(UNKNOWN_PROPERTY_KEY_STRATEGY)
    _, rendered = draw(bracket_property_values())
    return f"{name}{before}[{key}={rendered}]"


@st.composite
def specs_with_removed_provides_features(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    value = draw(
        st.text(
            alphabet="abcdefghijklmnopqrstuvwxyz =,-",
            min_size=1,
            max_size=32,
        )
    )
    quote = draw(st.sampled_from(QUOTE_CHARS))
    provides_features = f"provides_features={quote}{value}{quote}"
    if not draw(st.booleans()):
        return f"{name}{before}[{provides_features}]"
    build_number = f"build_number={draw(st.integers(min_value=0, max_value=1000))}"
    separator = draw(st.sampled_from([" ", ",", ", "]))
    if draw(st.booleans()):
        items = [provides_features, build_number]
    else:
        items = [build_number, provides_features]
    return f"{name}{before}[{items[0]}{separator}{items[1]}]"


@st.composite
def specs_with_empty_property_value(draw) -> str:
    package = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    key = draw(KNOWN_PROPERTY_KEY_STRATEGY)
    return f"{package}{before}[{key}=]"


@st.composite
def bare_operator_specs(draw) -> str:
    return draw(st.sampled_from(SPACED_OPERATORS))


@st.composite
def unclosed_bracket_specs(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    key = draw(KNOWN_PROPERTY_KEY_STRATEGY)
    separator = draw(st.sampled_from(["=", *BOOLEAN_OPERATORS]))
    value = draw(st.one_of(st.just(""), PROPERTY_TOKEN_STRATEGY))
    return f"{name}{before}[{key}{separator}{value}"


@st.composite
def invalid_name_shapes(draw) -> str:
    base = draw(DISTRIBUTABLE_BASE_STRATEGY)
    other = draw(DISTRIBUTABLE_BASE_STRATEGY)
    kind = draw(
        st.sampled_from(
            [
                "leading_dash",
                "leading_dot",
                "double_dash",
                "double_dot",
                "double_underscore",
                "triple_underscore",
                "leading_globstar",
                "trailing_globstar",
            ]
        )
    )
    if kind == "leading_dash":
        return f"-{base}"
    if kind == "leading_dot":
        return f".{base}"
    if kind == "double_dash":
        return f"{base}--{other}"
    if kind == "double_dot":
        return f"{base}..{other}"
    if kind == "double_underscore":
        return f"{base}__{other}"
    if kind == "triple_underscore":
        return f"___{base}"
    if kind == "leading_globstar":
        return f"**{base}"
    return f"{base}**"


@st.composite
def names_with_non_ascii(draw) -> str:
    base = draw(DISTRIBUTABLE_BASE_STRATEGY)
    character = draw(NON_ASCII_CHARACTER_STRATEGY)
    position = draw(st.integers(min_value=0, max_value=len(base)))
    return f"{base[:position]}{character}{base[position:]}"


@st.composite
def invalid_artifact_filenames(draw) -> str:
    version = draw(
        VERSION_LITERAL_STRATEGY.filter(
            lambda value: "-" not in value and "*" not in value
        )
    )
    build = draw(BUILD_STRATEGY)
    extension = draw(st.sampled_from(URL_EXTENSIONS))
    kind = draw(st.sampled_from(["invalid_name", "virtual", "space"]))
    if kind == "invalid_name":
        name = draw(invalid_name_shapes())
    elif kind == "virtual":
        name = f"__{draw(DISTRIBUTABLE_BASE_STRATEGY)}"
    else:
        name = f"{draw(DISTRIBUTABLE_BASE_STRATEGY)} {draw(DISTRIBUTABLE_BASE_STRATEGY)}"
    return f"{name}-{version}-{build}{extension}"


@st.composite
def specs_with_invalid_artifacts(draw) -> str:
    filename = draw(invalid_artifact_filenames())
    style = draw(st.sampled_from(["relative", "absolute", "channel", "url"]))
    if style == "relative":
        return f"relpath/to/{filename}"
    if style == "absolute":
        return f"/abs/path/to/{filename}"
    if style == "channel":
        return f"{draw(CHANNEL_BASE_STRATEGY)}::{filename}"
    host = draw(DISTRIBUTABLE_BASE_STRATEGY)
    subdir = draw(SUBDIR_STRATEGY)
    return f"https://{host}.example.com/relpath/to/{subdir}/{filename}"


@st.composite
def specs_with_glob_build_artifacts(draw) -> str:
    name = draw(
        DISTRIBUTABLE_BASE_STRATEGY.filter(lambda value: len(value) <= MAX_NAME_LENGTH)
    )
    version = draw(URL_VERSION_STRATEGY)
    build = draw(BUILD_GLOB_STRATEGY)
    extension = draw(st.sampled_from(URL_EXTENSIONS))
    filename = f"{name}-{version}-{build}{extension}"
    style = draw(st.sampled_from(["relative", "absolute", "url"]))
    if style == "relative":
        return f"relpath/to/{filename}"
    if style == "absolute":
        return f"/abs/path/to/{filename}"
    host = draw(DISTRIBUTABLE_BASE_STRATEGY)
    path = draw(channel_paths())
    subdir = draw(SUBDIR_STRATEGY)
    return f"https://{host}.example.com/{path}/{subdir}/{filename}"


@st.composite
def specs_with_invalid_build_numbers(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    kind = draw(
        st.sampled_from(["text", "glob", "float", "negative", "operator_text"])
    )
    if kind == "text":
        value = draw(st.from_regex(r"[a-z][a-z0-9]*", fullmatch=True))
    elif kind == "glob":
        value = draw(st.sampled_from(["*", "*substr*", "1*", "=*substr*"]))
    elif kind == "float":
        value = draw(st.from_regex(r"[0-9]+\.[0-9]+", fullmatch=True))
    elif kind == "negative":
        value = f"-{draw(st.integers(min_value=1, max_value=1000))}"
    else:
        operator = draw(st.sampled_from([">=", "<=", "==", "!=", "<", ">"]))
        text = draw(st.from_regex(r"[a-z]+", fullmatch=True))
        value = f"{operator}{text}"
    if draw(st.booleans()):
        quote = draw(st.sampled_from(QUOTE_CHARS))
        value = f"{quote}{value}{quote}"
    return f"{name}{before}[build_number={value}]"


@st.composite
def specs_with_invalid_checksums(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    key = draw(st.sampled_from(["md5", "sha256"]))
    maximum_length = 32 if key == "md5" else 64
    kind = draw(st.sampled_from(["non_hex", "too_long"]))
    if kind == "non_hex":
        value = draw(st.from_regex(r"[g-zG-Z]{1,8}", fullmatch=True))
    else:
        length = draw(
            st.integers(min_value=maximum_length + 1, max_value=maximum_length + 8)
        )
        value = draw(
            st.text(
                alphabet="0123456789abcdefABCDEF",
                min_size=length,
                max_size=length,
            )
        )
    if draw(st.booleans()):
        quote = draw(st.sampled_from(QUOTE_CHARS))
        value = f"{quote}{value}{quote}"
    return f"{name}{before}[{key}={value}]"


@st.composite
def specs_with_ordered_subdirs(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    operator = draw(st.sampled_from([">", "<", ">=", "<=", "~="]))
    raw = f"{operator}{draw(SUBDIR_STRATEGY)}"
    if draw(st.booleans()):
        quote = draw(st.sampled_from(QUOTE_CHARS))
        raw = f"{quote}{raw}{quote}"
    return f"{name}{before}[subdir={raw}]"


@st.composite
def specs_with_double_star_globs(draw) -> str:
    base = draw(DISTRIBUTABLE_BASE_STRATEGY)
    version = draw(
        VERSION_LITERAL_STRATEGY.filter(
            lambda value: "-" not in value and "*" not in value
        )
    )
    build = draw(BUILD_STRATEGY)
    kind = draw(
        st.sampled_from(
            ["bare", "name", "version", "build", "bracket_version", "bracket_build"]
        )
    )
    if kind == "bare":
        return draw(st.sampled_from(["**", "** **", "** ** ****"]))
    if kind == "name":
        form = draw(st.sampled_from(["leading", "trailing", "both"]))
        if form == "leading":
            return f"**{base}"
        if form == "trailing":
            return f"{base}**"
        return f"**{base}**"
    if kind == "version":
        return f"{base}={version}.**"
    if kind == "build":
        return f"{base}={version}={build}**"
    if kind == "bracket_version":
        return f"{base}[version='**']"
    return f"{base}={version}[build='**']"


@st.composite
def specs_with_non_ascii_build(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    build = draw(BUILD_STRATEGY)
    character = draw(NON_ASCII_CHARACTER_STRATEGY)
    position = draw(st.integers(min_value=0, max_value=len(build)))
    value = f"{build[:position]}{character}{build[position:]}"
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return f"{name}{before}[build={quote}{value}{quote}]"


@st.composite
def specs_with_disallowed_build_characters(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    version = draw(VERSION_LITERAL_STRATEGY)
    build = draw(BUILD_STRATEGY)
    character = draw(st.sampled_from(["@", "%", "-", ",", "(", ")", "|", "{", "?", ";"]))
    position = draw(st.integers(min_value=0, max_value=len(build)))
    invalid_build = f"{build[:position]}{character}{build[position:]}"
    if draw(st.booleans()):
        return f"{name}={version}={invalid_build}"
    return f'{name}[build="{invalid_build}"]'


@st.composite
def specs_with_unquoted_when(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    value = draw(
        st.one_of(
            st.sampled_from(["__unix", "__linux", "__win", "python"]),
            st.from_regex(r"[a-z][a-z0-9]*[=<>!~][^,\]\s]*", fullmatch=True),
        )
    )
    return f"{name}{before}[when={value}]"


@st.composite
def specs_with_invalid_when_expression(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    kind = draw(
        st.sampled_from(
            [
                "empty",
                "trailing_operator",
                "leading_operator",
                "missing_open_paren",
                "missing_close_paren",
                "space_separator",
                "positional_build",
                "nested_when",
            ]
        )
    )
    query = draw(when_sub_specs())
    operator = draw(st.sampled_from(["and", "or"]))
    if kind == "empty":
        expression = ""
    elif kind == "trailing_operator":
        expression = f"{query} {operator}"
    elif kind == "leading_operator":
        expression = f"{operator} {query}"
    elif kind == "missing_open_paren":
        expression = f"({query}"
    elif kind == "missing_close_paren":
        expression = f"{query})"
    elif kind == "space_separator":
        assignment = draw(st.sampled_from(ASSIGNMENT_OPERATORS[1:]))
        version = draw(VERSION_STRATEGY)
        expression = draw(
            st.sampled_from(
                [
                    f"{name} {assignment}{version}",
                    f"{name}{assignment} {version}",
                    f"{name} {version}",
                ]
            )
        )
    elif kind == "positional_build":
        expression = f"{name}={draw(VERSION_STRATEGY)}={draw(BUILD_STRATEGY)}"
    else:
        nested = draw(when_sub_specs())
        quoted = _quote_string(nested, "'")
        expression = f"{name}[when={quoted}]"
    quote = draw(st.sampled_from(QUOTE_CHARS))
    return f"{name}{before}[when={_quote_string(expression, quote)}]"


@st.composite
def specs_with_unquoted_bracket_version_operators(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    operator = draw(st.sampled_from(BOOLEAN_OPERATORS))
    version = draw(VERSION_STRATEGY)
    return f"{name}{before}[version{operator}{version}]"


@st.composite
def specs_with_invalid_extras(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    kind = draw(
        st.sampled_from(
            ["uppercase", "space", "colon", "star", "empty", "too_long", "bang"]
        )
    )
    valid = draw(EXTRA_NAME_STRATEGY)
    if kind == "uppercase":
        value = valid.upper()
        if value == valid:
            value = f"{valid}A"
        return f"{name}{before}[extras={value}]"
    if kind == "space":
        return f"{name}{before}[extras='{valid} {valid}']"
    if kind == "colon":
        return f"{name}{before}[extras={valid}:{valid}]"
    if kind == "star":
        return f"{name}{before}[extras={valid}*]"
    if kind == "empty":
        quote = draw(st.sampled_from(QUOTE_CHARS))
        return f"{name}{before}[extras={quote}{quote}]"
    if kind == "too_long":
        repetitions = 64 // len(valid) + 2
        return f"{name}{before}[extras={valid * repetitions}]"
    return f"{name}{before}[extras={valid}!]"


@st.composite
def specs_with_invalid_flags(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    kind = draw(
        st.sampled_from(
            [
                "uppercase",
                "dash",
                "dot",
                "empty_segment",
                "multiple_colons",
                "space",
            ]
        )
    )
    valid = draw(FLAG_ENTRY_STRATEGY)
    if kind == "uppercase":
        value = valid.upper()
        if value == valid:
            value = f"{valid}A"
        return f"{name}{before}[flags={value}]"
    if kind == "dash":
        return f"{name}{before}[flags={valid}-{valid}]"
    if kind == "dot":
        return f"{name}{before}[flags={valid}.{valid}]"
    if kind == "empty_segment":
        return f"{name}{before}[flags={valid}:]"
    if kind == "multiple_colons":
        return f"{name}{before}[flags={valid}:{valid}:{valid}]"
    return f"{name}{before}[flags='{valid} {valid}']"


@st.composite
def specs_with_malformed_flow_sequence(draw) -> str:
    name = draw(PACKAGE_NAME_STRATEGY)
    before = draw(st.text(alphabet=" \t\r\n", max_size=4))
    key = draw(st.sampled_from(["extras", "flags"]))
    valid = draw(EXTRA_NAME_STRATEGY if key == "extras" else FLAG_ENTRY_STRATEGY)
    other = draw(EXTRA_NAME_STRATEGY if key == "extras" else FLAG_ENTRY_STRATEGY)
    kind = draw(
        st.sampled_from(
            [
                "leading_comma",
                "double_comma",
                "unquoted_space",
                "newline",
                "missing_bracket",
            ]
        )
    )
    if kind == "leading_comma":
        rendered = f"[,{valid}]"
    elif kind == "double_comma":
        rendered = f"[{valid},,{other}]"
    elif kind == "unquoted_space":
        rendered = f"[{valid} {other}]"
    elif kind == "newline":
        newline = draw(st.sampled_from(["\n", "\r"]))
        rendered = f"[{valid},{newline}{other}]"
    else:
        rendered = f"[{valid}"
    return f"{name}{before}[{key}={rendered}]"
