from recommender.codenudge.service import StatementHTMLParser


def test_statement_parser_keeps_content_after_nested_div_closes():
    statement = (
        "Opening explanation " * 12
        + "<div><p>"
        + "Nested constraints and examples " * 8
        + "</p></div>"
        + "<p>"
        + "Final requirements and edge cases " * 8
        + "</p>"
    )
    html = (
        '<html><body><div class="problem-statement">'
        + statement
        + "</div><div>"
        + ("Navigation and unrelated page content " * 12)
        + "</div></body></html>"
    )

    parser = StatementHTMLParser()
    parser.feed(html)

    result = parser.get_statement()

    assert "Opening explanation" in result
    assert "Nested constraints and examples" in result
    assert "Final requirements and edge cases" in result
    assert "Navigation and unrelated page content" not in result
