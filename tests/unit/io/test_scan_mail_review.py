from quill.io.scanning.mail_review import (
    MailField,
    MailReview,
    extract_mail_review,
)


def test_extract_mail_review_keeps_sources_and_uncertainty():
    text = (
        "Consumers Energy\n"
        "To: Jane Listener\n"
        "December 1, 2026\n"
        "Amount due $84.12\n"
        "Due date December 20, 2026\n"
        "Utilities account\n"
        "Sincerely,\nTaylor Smith\n"
    )
    review = extract_mail_review(text)

    assert review.kind.value == "bill"
    assert review.sender.value == "Consumers Energy"
    assert review.recipient.value == "Jane Listener"
    assert review.amount.value == "$84.12"
    assert review.due.value
    assert review.category.value == "utilities"
    assert review.signed.value == "Taylor Smith"
    assert all(
        field.confidence > 0
        for field in (
            review.kind,
            review.sender,
            review.recipient,
            review.dated,
            review.due,
            review.amount,
            review.category,
        )
    )


def test_mail_review_json_round_trip_rejects_partial_data():
    review = MailReview(
        kind=MailField("bill", "Bill", 70),
        sender=MailField("Example", "Example", 70),
        recipient=MailField(),
        dated=MailField(),
        due=MailField(),
        amount=MailField("$1.00", "$1.00", 75),
        category=MailField("account", "account", 55),
    )
    assert MailReview.from_json(review.as_json()) == review
    assert MailReview.from_json({"kind": {}}) is None
