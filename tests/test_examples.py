import pytest
from parsimonious.exceptions import ParseError

from helpers import (
    parse_bracket_items,
    parse_extras,
    parse_flags,
    parse_matchspec,
    parse_package,
    parse_path,
    parse_url,
    parse_when,
)


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("pkg [version=1.0]", {"version": "1.0"}),
        ("pkg [version='=1.0']", {"version": "=1.0"}),
        ("pkg [version='==1.0']", {"version": "==1.0"}),
        ("pkg [version='!=1.0']", {"version": "!=1.0"}),
        ("pkg [version='~=1.0']", {"version": "~=1.0"}),
        ("pkg [version='<1.0']", {"version": "<1.0"}),
        ("pkg [version='<=1.0']", {"version": "<=1.0"}),
        ("pkg [version='>1.0']", {"version": ">1.0"}),
        ("pkg [version='>=1.0']", {"version": ">=1.0"}),
    ],
)
def test_bracket_quoted_version_operator_extraction(
    spec: str, expected: dict[str, str]
) -> None:
    assert parse_bracket_items(spec) == expected


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("pkg [version=<1.0]", {"version": "<1.0"}),
        ("pkg [version=>1.0]", {"version": ">1.0"}),
    ],
)
def test_unquoted_bracket_angle_operator_values(
    spec: str, expected: dict[str, str]
) -> None:
    assert parse_matchspec(spec) is not None
    assert parse_bracket_items(spec) == expected


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("pkg [license=MIT#1]", {"license": "MIT#1"}),
        ("pkg [license=MIT::1]", {"license": "MIT::1"}),
        ("pkg [license=foo#bar::baz]", {"license": "foo#bar::baz"}),
    ],
)
def test_unquoted_bracket_hash_and_double_colon_values(
    spec: str, expected: dict[str, str]
) -> None:
    assert parse_bracket_items(spec) == expected


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ('pkg [license="a\\"b"]', 'a"b'),
        ("pkg [license='a\\'b']", "a'b"),
        ("pkg [license='a\\\\b']", "a\\b"),
        ('pkg [license="a,b]=c d"]', "a,b]=c d"),
        ('pkg [license="a\\\\b\\"c,d]= e"]', 'a\\b"c,d]= e'),
    ],
)
def test_quoted_bracket_values(spec: str, expected: str) -> None:
    assert parse_bracket_items(spec) == {"license": expected}


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("pkg >=1.0 , <2.0", ">=1.0,<2.0"),
        ("pkg >=1.0 | <2.0", ">=1.0|<2.0"),
        ("pkg >=1.0| <2.0", ">=1.0|<2.0"),
        ("pkg >=1.0 |<2.0", ">=1.0|<2.0"),
    ],
)
def test_boolean_version_separator_whitespace(
    spec: str, expected: str
) -> None:
    assert parse_package(spec) == ("pkg", expected)


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ('pkg [version=">=1.0 , <2.0"]', ">=1.0,<2.0"),
        ('pkg [version=">=1.0 | <2.0"]', ">=1.0|<2.0"),
    ],
)
def test_bracketed_boolean_version_separator_whitespace(
    spec: str, expected: str
) -> None:
    assert parse_bracket_items(spec) == {"version": expected}


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("pkg#", ("pkg", None)),
        ("pkg #", ("pkg", None)),
        ("pkg#comment", ("pkg", None)),
        ("pkg #comment", ("pkg", None)),
    ],
)
def test_comment_forms(
    spec: str, expected: tuple[str, str | None]
) -> None:
    assert parse_package(spec) == expected


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("pkg [version=1.0]#a ]=! b", {"version": "1.0"}),
        ("pkg [version=1.0] #a ]=! b", {"version": "1.0"}),
    ],
)
def test_comment_with_bracket_and_operator_characters(
    spec: str, expected: dict[str, str]
) -> None:
    assert parse_bracket_items(spec) == expected


@pytest.mark.parametrize("extension", [".conda", ".tar.bz2", ".whl"])
def test_artifact_extensions(extension: str) -> None:
    filename = f"demo-1.0-py39_0{extension}"
    assert parse_path(filename) == filename
    url = f"https://example.com/linux-64/{filename}"
    assert parse_url(url) == url


@pytest.mark.parametrize(
    "spec",
    [
        "conda-forge::demo-1.0-build.conda",
        "conda-forge::https://example.com/linux-64/demo-1.0-build.conda",
        "https://example.com::demo-1.0-build.conda",
    ],
)
def test_channel_or_url_prefixed_artifact_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@pytest.mark.parametrize(
    "spec",
    [
        "https:demo-1.0-build.conda",
        "ht[://example.com/linux-64/demo-1.0-build.conda",
        "ht::tp://example.com/linux-64/demo-1.0-build.conda",
        "https://exa mple.com/linux-64/demo-1.0-build.conda",
        "https://example.com/dir?x/demo-1.0-build.conda",
        "https://example.com/linux-64/demo-1.0-build.conda?x=1",
        "https://example.com/linux-64|x/demo-1.0-build.conda",
        "https://[2001:db8::1/linux-64/demo-1.0-build.conda",
        "https://[2001:db8::1]x/linux-64/demo-1.0-build.conda",
        "https://[127.0.0.1]/linux-64/demo-1.0-build.conda",
        "https://user@@example.com/linux-64/demo-1.0-build.conda",
        "https://example.com:port/linux-64/demo-1.0-build.conda",
    ],
)
def test_malformed_url_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@pytest.mark.parametrize(
    "url",
    [
        "https://[2001:db8::1]/linux-64/demo-1.0-build.conda",
        "https://user:pass@example.com:8080/linux-64/demo-1.0-build.conda",
        "https://user!$&'()*+,;=@example.com/linux-64/demo-1.0-build.conda",
        "https://[::ffff:192.0.2.1]:443/linux-64/demo-1.0-build.conda",
        "https://example.com:/linux-64/demo-1.0-build.conda",
        "https://ex%41mple.com/my%20dir/linux-64/demo-1.0-build.conda",
        "https://example.com/linux-64/demo-1.0-build.tar.bz2",
        "file:///C:/packages/linux-64/demo-1.0-build.conda",
        "file:///srv/My%20Packages/linux-64/demo-1.0-build.conda",
    ],
)
def test_url_authority_and_path_matching(url: str) -> None:
    assert parse_url(url) == url


@pytest.mark.parametrize(
    "spec",
    [
        'pkg [license="abc]',
        "pkg [license='abc]",
        "pkg [license=\"abc']",
        "pkg [license='a'b]",
        "pkg [license=a'b']",
        "pkg [license='a''b']",
    ],
)
def test_invalid_quoted_value_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@pytest.mark.parametrize(
    "spec",
    [
        "pkg 1.0 'build'",
        'pkg 1.0 "build"',
        "pkg=1.0='build'",
        "pkg>=1.0 'build'",
        "pkg 1.0 a'b'",
    ],
)
def test_quoted_positional_build_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ('pkg [license="a\\\nb"]', "ab"),
        ('pkg [license="a\\\r\nb"]', "ab"),
        ("pkg [license='a\\\nb']", "ab"),
    ],
)
def test_escaped_newline_in_quoted_value_accepted(
    spec: str, expected: str
) -> None:
    assert parse_bracket_items(spec) == {"license": expected}


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ('numpy>=2[when="python>=3.10"]', {"when": "python>=3.10"}),
        ('pkg[when="__unix"]', {"when": "__unix"}),
        ('example[extras="group-name"]', {"extras": "group-name"}),
        ("pkg[extras= group-name ]", {"extras": "group-name"}),
        ("pkg[extras=\t'group-name'\t]", {"extras": "group-name"}),
        (
            "pkg[extras= group-name , flags= cuda ]",
            {"extras": "group-name", "flags": "cuda"},
        ),
        ('pkg[extras=["a", "b"]]', {"extras": ["a", "b"]}),
        ('pkg[extras=["a", "b",]]', {"extras": ["a", "b"]}),
        ('pkg[extras=["a", "b", ]]', {"extras": ["a", "b"]}),
        ("pkg[flags=[cuda, blas:mkl,]]", {"flags": ["cuda", "blas:mkl"]}),
        ("pkg[flags=[cuda,]]", {"flags": ["cuda"]}),
        ("pkg[extras=[]]", {"extras": []}),
        ("pkg[flags=**]", {"flags": "**"}),
        ("pkg[flags=blas:**]", {"flags": "blas:**"}),
        (
            'pkg[version=">=3.1", flags=["cuda", "blas:*"]]',
            {"version": ">=3.1", "flags": ["cuda", "blas:*"]},
        ),
    ],
)
def test_conditional_extras_flags_examples(
    spec: str, expected: dict[str, str | list[str]]
) -> None:
    assert parse_bracket_items(spec) == expected


@pytest.mark.parametrize(
    "spec",
    [
        'pkg[when="python"]',
        'pkg[when="python=3.10"]',
        'pkg[when="python>=3.10"]',
        'pkg[when="python[version=\'>=3.10\']"]',
        'pkg[when="__linux"]',
        'pkg[when="python>=3.10 and __linux"]',
        'pkg[when="python>=3.10 or (python<3.9 and __unix)"]',
        'pkg[when="pkg[extras=\'test\']"]',
        'pkg[when="pkg[build=py39_0]"]',
        'pkg[when="pkg[license=\'a and b\']"]',
    ],
)
def test_when_inner_expressions(spec: str) -> None:
    assert parse_when(spec) is not None


@pytest.mark.parametrize(
    "spec",
    [
        "pkg=1.8",
        "pkg =1.8",
        "pkg 1.8.*",
        "pkg 1.8.* *",
        "pkg=1.8.*",
        "pkg=1.8.*=*",
        "pkg =1.8.* *",
        "pkg ==1.8.* *",
        "pkg[version=1.8.*]",
        'pkg[version="1.8.*"]',
        "pkg 1.8",
        "pkg 1.8 *",
        "pkg==1.8",
        "pkg=1.8=*",
        "pkg==1.8=*",
        "pkg ==1.8 *",
        "pkg[version=1.8]",
        'pkg[version="1.8"]',
        "foo 1.0 py27_0",
        "foo=1.0=py27_0",
        "conda-forge::foo[version=1.0.*]",
        "conda-forge/linux-64::foo>=1.0",
        "*/linux-64::foo>=1.0",
    ],
)
def test_cep29_examples_parse(spec: str) -> None:
    assert parse_matchspec(spec) is not None


def test_conditional_extras_flags_extractors() -> None:
    spec = 'pkg[extras=["test"], flags=[cuda], when="python>=3.10"]'
    assert parse_when(spec) == "python>=3.10"
    assert parse_extras(spec) == ["test"]
    assert parse_flags(spec) == ["cuda"]
    assert parse_when("pkg") is None
    assert parse_extras("pkg") is None
    assert parse_flags("pkg") is None


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("pkg ^1.0$", ("pkg", "^1.0$")),
        ("pkg (1.0|2.0)", ("pkg", "(1.0|2.0)")),
        ("pkg ((a|b),c)", ("pkg", "((a|b),c)")),
        ("pkg >=1.0,^a$", ("pkg", ">=1.0,^a$")),
        ("pkg ^a b$", ("pkg", "^a b$")),
        ("pkg 1.0,^a b$", ("pkg", "1.0,^a b$")),
    ],
)
def test_standalone_regex_and_group_versions_accepted(
    spec: str, expected: tuple[str, str]
) -> None:
    assert parse_package(spec) == expected


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("foo.conda", ("foo.conda", None)),
        ("foo.tar.bz2", ("foo.tar.bz2", None)),
        ("foo.whl", ("foo.whl", None)),
        ("foo-bar.conda", ("foo-bar.conda", None)),
        ("conda-forge::foo.whl", ("foo.whl", None)),
    ],
)
def test_non_artifact_extension_names_parse_as_packages(
    spec: str, expected: tuple[str, str | None]
) -> None:
    assert parse_package(spec) == expected


@pytest.mark.parametrize("filename", ["foo.conda", "foo-bar.conda", "foo.whl"])
def test_bracketed_non_artifact_filename_values(filename: str) -> None:
    assert parse_bracket_items(f"*[fn={filename}]") == {"fn": filename}


@pytest.mark.parametrize(
    "filename",
    [
        "demo-1.0-build.conda",
        "demo-1.0-build.tar.bz2",
        "demo-1.0-build.whl",
        "my-pkg-name.conda",
    ],
)
def test_artifact_shaped_filenames_parse_as_paths(filename: str) -> None:
    assert parse_path(filename) == filename


@pytest.mark.parametrize("spec", ["dir/foo.conda", "dir/foo-bar.whl"])
def test_directory_prefixed_non_artifact_filename_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("pkg [license=r'a\\b']", "a\\b"),
        ('pkg [license=R"a\\n"]', "a\\n"),
        ("pkg [license=u'x']", "x"),
        ('pkg [license=U"x"]', "x"),
        ("pkg [license='''a'b''']", "a'b"),
        ('pkg [license="""a\nb"""]', "a\nb"),
        ("pkg [license=r'''a\\b''']", "a\\b"),
        ("pkg [license='''a\\\nb''']", "ab"),
    ],
)
def test_prefixed_and_triple_quoted_values(spec: str, expected: str) -> None:
    assert parse_bracket_items(spec) == {"license": expected}


@pytest.mark.parametrize(
    "spec",
    [
        "pkg [license=b'x']",
        "pkg [license=f'x']",
        "pkg [license=rb'x']",
        "pkg [license='\\q']",
        "pkg [license='''\\q''']",
    ],
)
def test_bytes_fstring_and_invalid_escape_values_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)

