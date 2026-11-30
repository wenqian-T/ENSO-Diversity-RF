
"""Extract all submitted figures and tables from the final Word files."""

import argparse
import csv
import re
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table

PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_SUBMISSION = PROJECT / "report" / "submission"
BODY = "大气海洋AI大作业-v2.docx"
SUPPLEMENT = "附表.docx"

TABLES = {
    "S1": "Table_S1_EOF.csv",
    "S2a": "Table_S2a_Expanding_Window.csv",
    "S2b": "Table_S2b_Final_Splits.csv",
    "S2c": "Table_S2c_Test_Target_Months.csv",
    "S3a": "Table_S3a_EMI_Hyperparameters.csv",
    "S3b": "Table_S3b_Nino3_Nino4_Hyperparameters.csv",
}


def paragraph_text(element):
    return "".join(element.xpath(".//w:t/text()")).strip()


def extract_figure(doc, caption_pattern, destination):
    preceding = None
    for block in doc.element.body:
        if block.tag != qn("w:p"):
            continue
        text = paragraph_text(block)
        if re.match(caption_pattern, text):
            if preceding is None:
                raise ValueError(f"Figure caption has no preceding paragraph: {text}")
            images = preceding.xpath(".//a:blip/@r:embed")
            vector = [element.get(qn("r:embed")) for element in preceding.iter()
                      if element.tag.endswith("}svgBlip")]
            if len(images) != 1 or len(vector) > 1:
                raise ValueError(f"Expected one embedded image before: {text}")
            part = doc.part.related_parts[images[0]]
            if part.content_type != "image/png":
                raise ValueError(f"Unexpected figure media type: {part.content_type}")
            destination.write_bytes(part.blob)
            if vector:
                vector_part = doc.part.related_parts[vector[0]]
                if not str(vector_part.partname).endswith(".svg"):
                    raise ValueError(f"Unexpected vector part: {vector_part.partname}")
                destination.with_suffix(".svg").write_bytes(vector_part.blob)
            return
        preceding = block
    raise ValueError(f"Figure caption not found: {caption_pattern}")


def extract_tables(doc, directory):
    table_id = None
    saved = set()
    for block in doc.element.body:
        if block.tag == qn("w:p"):
            heading = re.match(r"^表\s*(S\d+[abc]?)\s+", paragraph_text(block), re.IGNORECASE)
            if heading:
                table_id = heading.group(1)
        elif block.tag == qn("w:tbl"):
            if table_id not in TABLES or table_id in saved:
                raise ValueError(f"Unexpected or duplicate supplementary table: {table_id}")
            table = Table(block, doc)
            with (directory / TABLES[table_id]).open("w", encoding="utf-8-sig", newline="") as out:
                csv.writer(out).writerows([cell.text for cell in row.cells] for row in table.rows)
            saved.add(table_id)
            table_id = None
    if saved != TABLES.keys():
        raise ValueError(f"Missing supplementary tables: {TABLES.keys() - saved}")


def export(submission):
    figures = submission / "figures"
    tables = submission / "tables"
    figures.mkdir(parents=True, exist_ok=True)
    tables.mkdir(parents=True, exist_ok=True)
    body = Document(submission / BODY)
    supplement = Document(submission / SUPPLEMENT)
    main_figures = {1: "Fig01_RF_Framework.png", 2: "Fig02_EMI_Prediction_Skill.png",
                    3: "Fig03_Nov2023_SST_Anomalies.png", 4: "Fig04_Equatorial_SST_Evolution.png"}
    for n, name in main_figures.items():
        extract_figure(body, rf"^图\s*{n}\s+", figures / name)
    extract_figure(supplement, r"^图\s*S1\s+", figures / "FigS1_Study_Domains.png")
    body_tables = body.tables
    if len(body_tables) != 1:
        raise ValueError(f"Expected one body table, got {len(body_tables)}")
    with (tables / "Table_01_EMI_Train_Test_RMSE.csv").open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([cell.text for cell in row.cells] for row in body_tables[0].rows)
    extract_tables(supplement, tables)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission", type=Path, default=DEFAULT_SUBMISSION)
    args = parser.parse_args()
    export(args.submission)
    print(f"Exported final submission figures and tables to {args.submission}")

