from src.prompt import OPEN_SYSTEM_PROMPT, build_messages, format_context


def test_context_is_numbered_in_the_system_prompt():
    messages = build_messages("What is attention?", ["first chunk", "second chunk"])

    assert messages[0]["role"] == "system"
    assert "[1] first chunk" in messages[0]["content"]
    assert "[2] second chunk" in messages[0]["content"]


def test_question_is_the_last_user_turn():
    messages = build_messages("What is attention?", ["ctx"])

    assert messages[-1] == {"role": "user", "content": "What is attention?"}


def test_only_the_most_recent_history_is_kept():
    history = [
        {"role": "user" if i % 2 == 0 else "assistant", "content": f"m{i}"}
        for i in range(14)
    ]

    messages = build_messages("new question", ["ctx"], history)

    assert [message["content"] for message in messages[1:-1]] == [f"m{i}" for i in range(4, 14)]


def test_without_context_the_model_answers_from_its_own_knowledge():
    messages = build_messages("hello", [])

    assert messages[0]["content"] == OPEN_SYSTEM_PROMPT


def test_format_context_numbers_from_one():
    assert format_context(["a", "b"]) == "[1] a\n\n[2] b"
