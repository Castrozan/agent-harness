from hypothesis import given
from hypothesis import strategies as st
from query_document import LINE_TYPES, SEARCH_TYPES, InvalidQuery, query_document

ARGUMENTS = st.lists(
    st.one_of(
        st.text(max_size=40),
        st.builds(
            lambda line_type, text: f"{line_type}:{text}",
            st.sampled_from((*LINE_TYPES, "expand", "LEX", " vec ")),
            st.text(max_size=40),
        ),
    ),
    max_size=5,
)


@given(ARGUMENTS)
def test_an_accepted_query_holds_only_typed_single_line_searches(arguments):
    try:
        document = query_document(arguments)
    except InvalidQuery:
        return
    lines = document.split("\n")
    line_types = [line.split(": ", 1)[0] for line in lines]
    assert len(lines) == len(arguments)
    assert all(line_type in LINE_TYPES for line_type in line_types)
    assert any(line_type in SEARCH_TYPES for line_type in line_types)
    assert all(line.count('"') % 2 == 0 for line in lines)
    assert all(
        any(character.isalnum() for character in line.split(": ", 1)[1])
        for line in lines
    )
