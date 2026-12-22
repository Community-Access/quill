from quill.io.scanning.ai_context import (
    LibraryAiPage,
    library_question_context,
    library_question_prompt,
    mail_verification_context,
    mail_verification_prompt,
    ocr_ambiguity_context,
    ocr_ambiguity_prompt,
    table_structure_context,
    table_structure_prompt,
)
from quill.io.scanning.attempts import ScanRecognition, ScanRecognitionLine
from quill.io.scanning.mail_review import MailField, MailReview
from quill.io.scanning.table_layout import TableBlock, TableGrid


def test_ocr_context_cites_page_model_line_and_corrected_text():
    attempts = [
        ScanRecognition(
            "model-a",
            "Engine A",
            "Invoice 42",
            lines=(ScanRecognitionLine("Invoice 42", 81, (10, 20, 120, 40)),),
        ),
        ScanRecognition(
            "model-b",
            "Engine B",
            "Invoice 4Z",
            lines=(ScanRecognitionLine("Invoice 4Z", 63, (10, 20, 120, 40)),),
        ),
    ]
    context = ocr_ambiguity_context(7, "Invoice 42", attempts)
    assert "[page 7, corrected line 1]" in context
    assert "[page 7, Engine A, line 1, confidence 81%]" in context
    assert "[page 7, Engine B, line 1, confidence 63%]" in context
    assert "C:\\private" not in context
    prompt = ocr_ambiguity_prompt(context)
    assert "Never invent a word" in prompt
    assert "Do not change the corrected text" in prompt


def test_table_context_and_prompt_keep_exact_row_column_sources():
    grid = TableGrid(
        blocks=(
            TableBlock(1, 1, "Item", (10, 20, 100, 40)),
            TableBlock(1, 2, "Amount", (120, 20, 220, 40)),
        ),
        rows=1,
        columns=2,
        header_rows=1,
        reliable=True,
    )
    context = table_structure_context(3, grid)
    assert "[page 3, table]" in context
    assert "[page 3, row 1, column 2, source x=120-220, y=20-40] Amount" in context
    assert "Do not claim the table was changed" in table_structure_prompt(context)


def _mail_review() -> MailReview:
    return MailReview(
        kind=MailField("bill", "BILL", 60),
        sender=MailField("City Power", "From: City Power", 75),
        recipient=MailField(),
        dated=MailField(),
        due=MailField("Friday", "Due Friday", 70),
        amount=MailField("$42.10", "Amount $42.10", 80),
        category=MailField("utilities", "electric service", 55),
    )


def test_mail_context_keeps_source_and_prompt_forbids_actions():
    context = mail_verification_context(
        2, "From: City Power\nDue Friday\nAmount $42.10", _mail_review()
    )
    assert "[page 2, local mail field sender, confidence 75%]" in context
    assert "source='From: City Power'" in context
    prompt = mail_verification_prompt(context)
    assert "Never send, pay, file, reply, move, delete" in prompt
    assert "The person must review every change" in prompt


def test_library_context_omits_sensitive_pages_and_requires_filename_page_citations():
    pages = [
        LibraryAiPage("bills.qscan", 1, "Due Friday", title="Bills"),
        LibraryAiPage("cards.qscan", 2, "Secret card", sensitive=True),
    ]
    context = library_question_context(pages)
    assert "[bills.qscan, page 1; title: Bills]" in context
    assert "Secret card" not in context
    assert "1 sensitive card-side page(s) were not included" in context
    prompt = library_question_prompt("When is it due?", context)
    assert "Every factual sentence must cite" in prompt
    assert "[filename, page N]" in prompt
