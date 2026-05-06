import typer
from pathlib import Path
from .engine import DocumentEngine
from .watermark import WatermarkManager
from .auditor import Auditor
import json
import re

def escape_latex(text):
    """Escapes special LaTeX characters."""
    if not text: return ""
    chars = {
        '&': r'\&',
        '%': r'\%',
        '$': r'\$',
        '#': r'\#',
        '_': r'\_',
        '{': r'\{',
        '}': r'\}',
        '~': r'\textasciitilde{}',
        '^': r'\textasciicircum{}',
    }
    regex = re.compile('|'.join(re.escape(str(k)) for k in chars.keys()))
    return regex.sub(lambda mo: chars[mo.group(0)], str(text))

app = typer.Typer()

@app.command()
def produce(
    input_md: Path = typer.Argument(..., help="Path to the source Markdown file"),
    output_pdf: Path = typer.Option(None, "--output", "-o", help="Path for the generated PDF"),
    recipient: str = typer.Option(None, "--recipient", "-r", help="Recipient name for the watermark"),
    non_safe: bool = typer.Option(False, "--non-safe", help="Enable recipient-specific watermarking"),
    context_json: str = typer.Option(None, "--context", "-c", help="JSON string for additional template variables"),
    title: str = typer.Option("BeeOps Document", "--title", "-t", help="Document title"),
    template: str = typer.Option(None, "--template", help="Latex template name (e.g. bp_template.tex)"),
    mode: str = typer.Option("chapter", "--mode", help="Generation mode: 'chapter' or 'book'"),
    enable_front: bool = typer.Option(True, "--enable-front/--no-front", help="Enable/disable frontispizio")
):
    """
    BeeOps Document Production Pipeline.
    Generates professional PDFs with optional watermarking.
    """

    # Load context
    context = {}
    if context_json:
        context = json.loads(context_json)
    
    context.setdefault('title', title)
    context.setdefault('recipient', recipient if recipient else "Internal Use")
    context['mode'] = mode

    # Run engine
    engine = DocumentEngine()
    auditor = Auditor()
    
    # Handle Input Files
    input_files = []
    if mode == "book":
        # If input_md is a directory, get all BO-*.md files inside
        input_path = Path(input_md)
        if input_path.is_dir():
            input_files = sorted(list(input_path.glob("BO-*.md")))
        else:
            # If a single file is passed in book mode, we assume it's the directory of that file
            input_files = sorted(list(input_path.parent.glob("BO-*.md")))
        
        # EXCLUDE Indice Generale (00) from Book mode
        input_files = [f for f in input_files if "-00 -" not in f.name]
        
        if not input_files:
            typer.secho(f"No chapters found in {input_path}", fg=typer.colors.RED)
            raise typer.Exit(1)
            
        # Collect version history from all chapters
        version_history = []
        for p in input_files:
            meta = engine.extract_metadata(p)
            doc_full_name = meta.get("Documento", p.stem)
            # Extract only the chapter title (after the last colon)
            chapter_name = doc_full_name.split(":")[-1].strip() if ":" in doc_full_name else doc_full_name
            
            version_history.append({
                "id": escape_latex(meta.get("ID", "N/A")),
                "name": escape_latex(chapter_name),
                "version": escape_latex(meta.get("Versione", "N/A")),
                "date": escape_latex(meta.get("Data", "N/A"))
            })
        context['version_history'] = version_history
        input_target = input_files # List of paths
    else:
        input_target = Path(input_md) # Single path
        input_files = [input_target]

    # Auto-detect template and templates_dir if not provided
    input_base_dir = input_files[0].parent
    if not template:
        search_str = str(input_files[0])
        if "business_plan" in search_str:
            template = "bp_template.tex"
            templates_dir = input_base_dir / "templates"
        elif "manuale_gestione_operativa" in search_str:
            template = "mgo_template.tex"
            templates_dir = input_base_dir / "templates"
        else:
            template = "base.tex"
            templates_dir = Path("templates/latex")
    else:
        # If template is provided, assume it's in the document's templates folder or root templates
        templates_dir = input_base_dir / "templates"
        if not templates_dir.exists():
            templates_dir = Path("templates/latex")

    context['enable_front'] = enable_front
    # Set relative asset paths for the template
    context['logo_path'] = f"{input_base_dir.name}/images/logo_beeops.png"
    context['mini_logo_path'] = f"{input_base_dir.name}/images/mini_logo.png"

    # Determine Output Path
    if not output_pdf:
        base_dir = input_files[0].parent
        products_dir = base_dir / "products"
        if mode == "book":
            target_dir = products_dir / "book"
            doc_type = "BP" if "business_plan" in str(base_dir) else "MGO"
            output_pdf = target_dir / f"BeeOps_{doc_type}_Full.pdf"
        else:
            target_dir = products_dir / "chapters"
            output_pdf = target_dir / f"{input_files[0].stem}.pdf"
    
    output_pdf = Path(output_pdf)
    output_pdf.parent.mkdir(parents=True, exist_ok=True)

    # Handle watermarking
    watermark_latex = ""
    if non_safe:
        corporate_text = "BeeOps Agri & Defense - Confidential" if "bp" in template else "BeeOps - Internal Use Only"
        watermark_latex = WatermarkManager.get_watermark_latex(recipient=recipient, corporate_text=corporate_text)
    else:
        watermark_latex = WatermarkManager.get_watermark_latex() # Corporate only

    context['watermark_code'] = watermark_latex
    context['metadata_code'] = WatermarkManager.get_safe_metadata_latex(title=title)

    # Run engine with the detected templates_dir
    engine = DocumentEngine(templates_dir=templates_dir)
    auditor = Auditor()

    typer.echo(f"Generating PDF for: {input_md} (Mode: {mode}) using template: {template} in {templates_dir}...")
    
    try:
        engine.create_pdf(input_target, output_pdf, context, template_name=template, non_safe=non_safe)
        typer.echo(f"Success! Document saved to: {output_pdf}")
        auditor.log_generation(input_md, recipient, non_safe, output_pdf)
    except Exception as e:
        error_msg = str(e)
        typer.secho(f"Error: {error_msg}", fg=typer.colors.RED)
        auditor.log_generation(input_md, recipient, non_safe, output_pdf, status="ERROR", error_message=error_msg)
        raise typer.Exit(code=1)

if __name__ == "__main__":
    app()
