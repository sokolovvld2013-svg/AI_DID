"""DOCX: автонумерация пунктов Word попадает в извлечённый текст.

Word хранит номера пунктов в numbering.xml, а не в тексте абзаца. Без этого
модель проверки не видит «6.1.» и путает соседние пункты (6.1/6.2).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from lawyer.doc_processor import load_document

docx = pytest.importorskip("docx")


def _add_numbering_definition(document) -> None:
    """Добавить в документ многоуровневую нумерацию: 6. → 6.1. → 6.2."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    numbering = document.part.numbering_part.element
    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), "90")
    for ilvl, template in ((0, "%1."), (1, "%1.%2.")):
        lvl = OxmlElement("w:lvl")
        lvl.set(qn("w:ilvl"), str(ilvl))
        start = OxmlElement("w:start")
        start.set(qn("w:val"), "6" if ilvl == 0 else "1")
        fmt = OxmlElement("w:numFmt")
        fmt.set(qn("w:val"), "decimal")
        lvl_text = OxmlElement("w:lvlText")
        lvl_text.set(qn("w:val"), template)
        lvl.append(start)
        lvl.append(fmt)
        lvl.append(lvl_text)
        abstract.append(lvl)

    first_num = numbering.find(qn("w:num"))
    if first_num is not None:
        first_num.addprevious(abstract)
    else:
        numbering.append(abstract)

    num = OxmlElement("w:num")
    num.set(qn("w:numId"), "90")
    abstract_id = OxmlElement("w:abstractNumId")
    abstract_id.set(qn("w:val"), "90")
    num.append(abstract_id)
    numbering.append(num)


def _add_override_numbering_definition(document) -> None:
    """Нумерация заголовков с полным переопределением уровня: старт с 2.

    Так Word хранит список, который визуально начинается с «2.», хотя
    abstractNum начинается с 1. Без чтения вложенного w:lvl из w:lvlOverride
    заголовок «СРОК ДЕЙСТВИЯ» получает номер 1 вместо 2.
    """
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    numbering = document.part.numbering_part.element
    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), "91")
    lvl = OxmlElement("w:lvl")
    lvl.set(qn("w:ilvl"), "0")
    start = OxmlElement("w:start")
    start.set(qn("w:val"), "1")
    fmt = OxmlElement("w:numFmt")
    fmt.set(qn("w:val"), "decimal")
    lvl_text = OxmlElement("w:lvlText")
    lvl_text.set(qn("w:val"), "%1.")
    lvl.append(start)
    lvl.append(fmt)
    lvl.append(lvl_text)
    abstract.append(lvl)

    first_num = numbering.find(qn("w:num"))
    if first_num is not None:
        first_num.addprevious(abstract)
    else:
        numbering.append(abstract)

    num = OxmlElement("w:num")
    num.set(qn("w:numId"), "91")
    abstract_id = OxmlElement("w:abstractNumId")
    abstract_id.set(qn("w:val"), "91")
    num.append(abstract_id)

    override = OxmlElement("w:lvlOverride")
    override.set(qn("w:ilvl"), "0")
    override_lvl = OxmlElement("w:lvl")
    override_lvl.set(qn("w:ilvl"), "0")
    override_start = OxmlElement("w:start")
    override_start.set(qn("w:val"), "2")
    override_fmt = OxmlElement("w:numFmt")
    override_fmt.set(qn("w:val"), "decimal")
    override_text = OxmlElement("w:lvlText")
    override_text.set(qn("w:val"), "%1.")
    override_lvl.append(override_start)
    override_lvl.append(override_fmt)
    override_lvl.append(override_text)
    override.append(override_lvl)
    num.append(override)
    numbering.append(num)


def _add_continuation_numbering_definition(document) -> None:
    """Список, который начинается с подпунктов уровня 1, а затем продолжается
    заголовком уровня 0. Так в договоре: п. 1.3–1.5 идут перед разделом 2.
    """
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    numbering = document.part.numbering_part.element
    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), "92")
    for ilvl, start_val, template in ((0, "1", "%1."), (1, "3", "%1.%2.")):
        lvl = OxmlElement("w:lvl")
        lvl.set(qn("w:ilvl"), str(ilvl))
        start = OxmlElement("w:start")
        start.set(qn("w:val"), start_val)
        fmt = OxmlElement("w:numFmt")
        fmt.set(qn("w:val"), "decimal")
        lvl_text = OxmlElement("w:lvlText")
        lvl_text.set(qn("w:val"), template)
        lvl.append(start)
        lvl.append(fmt)
        lvl.append(lvl_text)
        abstract.append(lvl)

    first_num = numbering.find(qn("w:num"))
    if first_num is not None:
        first_num.addprevious(abstract)
    else:
        numbering.append(abstract)

    num = OxmlElement("w:num")
    num.set(qn("w:numId"), "92")
    abstract_id = OxmlElement("w:abstractNumId")
    abstract_id.set(qn("w:val"), "92")
    num.append(abstract_id)
    numbering.append(num)


def _add_numbered_paragraph(document, text: str, ilvl: int, num_id: str = "90"):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    paragraph = document.add_paragraph(text)
    p_pr = paragraph._p.get_or_add_pPr()
    num_pr = OxmlElement("w:numPr")
    level = OxmlElement("w:ilvl")
    level.set(qn("w:val"), str(ilvl))
    number = OxmlElement("w:numId")
    number.set(qn("w:val"), num_id)
    num_pr.append(level)
    num_pr.append(number)
    p_pr.append(num_pr)
    return paragraph


def test_load_document_restores_multilevel_clause_numbers(tmp_path: Path) -> None:
    document = docx.Document()
    _add_numbering_definition(document)
    _add_numbered_paragraph(document, "ОБЕСПЕЧЕНИЕ ИСПОЛНЕНИЯ ОБЯЗАТЕЛЬСТВ", 0)
    _add_numbered_paragraph(document, "Обеспечительный взнос является способом обеспечения.", 1)
    _add_numbered_paragraph(document, "Арендатор перечисляет сумму обеспечительного взноса.", 1)

    path = tmp_path / "contract.docx"
    document.save(str(path))

    text = load_document(path)[0]["text"]

    assert "6. ОБЕСПЕЧЕНИЕ ИСПОЛНЕНИЯ ОБЯЗАТЕЛЬСТВ" in text
    assert "6.1. Обеспечительный взнос является способом обеспечения." in text
    assert "6.2. Арендатор перечисляет сумму обеспечительного взноса." in text


def test_load_document_uses_full_level_override_start(tmp_path: Path) -> None:
    """Заголовки продолжают ручную нумерацию: 1., затем 2., 3.

    В исходном договоре первый раздел «1. ПРЕДМЕТ ДОГОВОРА» набран вручную,
    а следующие заголовки идут автонумерацией со стартом 2. Раньше извлечение
    давало «1. СРОК ДЕЙСТВИЯ», «2. ПЕРЕУСТРОЙСТВО» и ломало нумерацию.
    """
    document = docx.Document()
    _add_override_numbering_definition(document)
    document.add_paragraph("1. ПРЕДМЕТ ДОГОВОРА")
    _add_numbered_paragraph(document, "СРОК ДЕЙСТВИЯ ДОГОВОРА", 0, num_id="91")
    _add_numbered_paragraph(document, "ПЕРЕУСТРОЙСТВО ОБЪЕКТА", 0, num_id="91")

    path = tmp_path / "contract_override.docx"
    document.save(str(path))

    text = load_document(path)[0]["text"]

    assert "1. ПРЕДМЕТ ДОГОВОРА" in text
    assert "2. СРОК ДЕЙСТВИЯ ДОГОВОРА" in text
    assert "3. ПЕРЕУСТРОЙСТВО ОБЪЕКТА" in text
    assert "1. СРОК ДЕЙСТВИЯ ДОГОВОРА" not in text


def test_load_document_continues_section_after_subclauses(tmp_path: Path) -> None:
    """Подпункты 1.3–1.5 перед заголовком не сбрасывают нумерацию раздела.

    Реальный договор: «1. ПРЕДМЕТ», затем п. 1.3–1.5, затем «2. СРОК ДЕЙСТВИЯ».
    Раньше извлечение давало «1. СРОК ДЕЙСТВИЯ», «2. ПЕРЕУСТРОЙСТВО» и
    провоцировало ложное замечание о разрушенной нумерации.
    """
    document = docx.Document()
    _add_continuation_numbering_definition(document)
    document.add_paragraph("1. ПРЕДМЕТ ДОГОВОРА")
    _add_numbered_paragraph(document, "Подпункт первый", 1, num_id="92")
    _add_numbered_paragraph(document, "Подпункт второй", 1, num_id="92")
    _add_numbered_paragraph(document, "СРОК ДЕЙСТВИЯ ДОГОВОРА", 0, num_id="92")
    _add_numbered_paragraph(document, "ПЕРЕУСТРОЙСТВО ОБЪЕКТА", 0, num_id="92")

    path = tmp_path / "contract_continuation.docx"
    document.save(str(path))

    text = load_document(path)[0]["text"]

    assert "1.3. Подпункт первый" in text
    assert "1.4. Подпункт второй" in text
    assert "2. СРОК ДЕЙСТВИЯ ДОГОВОРА" in text
    assert "3. ПЕРЕУСТРОЙСТВО ОБЪЕКТА" in text
    assert "1. СРОК ДЕЙСТВИЯ ДОГОВОРА" not in text


def test_load_document_restores_style_based_numbering(tmp_path: Path) -> None:
    document = docx.Document()
    document.add_paragraph("Первый пункт", style="List Number")
    document.add_paragraph("Второй пункт", style="List Number")

    path = tmp_path / "list.docx"
    document.save(str(path))

    text = load_document(path)[0]["text"]

    assert "1. Первый пункт" in text
    assert "2. Второй пункт" in text


def test_load_document_does_not_double_number_clauses(tmp_path: Path) -> None:
    document = docx.Document()
    _add_numbering_definition(document)
    _add_numbered_paragraph(document, "6.1. Уже пронумерованный пункт", 1)

    path = tmp_path / "numbered.docx"
    document.save(str(path))

    text = load_document(path)[0]["text"]

    assert "6.1. Уже пронумерованный пункт" in text
    assert "6.1. 6.1." not in text
