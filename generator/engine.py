from jinja2 import Environment, FileSystemLoader
import pypandoc
from pathlib import Path
from .watermark import WatermarkManager
import yaml
import subprocess
import os

class DocumentEngine:
    def __init__(self, templates_dir=None):
        self.templates_dir = Path(templates_dir) if templates_dir else Path("templates/latex")
        self.env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            autoescape=False,
            block_start_string='<<%',
            block_end_string='%>>',
            variable_start_string='<<',
            variable_end_string='>>',
            comment_start_string='<#',
            comment_end_string='#>'
        )

    def render_markdown(self, md_content, context):
        """Renders Jinja2 tags inside markdown content."""
        template = self.env.from_string(md_content)
        return template.render(**context)

    def extract_metadata(self, md_path):
        """Extracts YAML metadata from a markdown file."""
        with open(md_path, 'r', encoding='utf-8') as f:
            content = f.read()
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                return yaml.safe_load(parts[1])
        return {}

    def md_to_latex(self, md_text):
        """Converts Markdown to LaTeX snippet using pandoc."""
        # Use --wrap=none to avoid breaking titles into multiple lines
        # Use gfm (GitHub Flavored Markdown) for better parsing
        return pypandoc.convert_text(md_text, 'latex', format='gfm', extra_args=['--wrap=none'])

    def create_pdf(self, md_path, output_path, context, template_name="base.tex", non_safe=False):
        """Main method to generate PDF from Markdown."""
        # Check if we are dealing with multiple files (merged)
        if isinstance(md_path, list):
            md_content = ""
            for p in md_path:
                with open(p, 'r', encoding='utf-8') as f:
                    # Strip YAML frontmatter from individual chapters when merging
                    c = f.read()
                    if c.startswith("---"):
                        parts = c.split("---", 2)
                        if len(parts) >= 3:
                            c = parts[2]
                    md_content += c + "\n\nPB_MARKER\n\n"
            temp_prefix = "merged_doc"
        else:
            md_path = Path(md_path)
            with open(md_path, 'r', encoding='utf-8') as f:
                md_content = f.read()
            temp_prefix = md_path.stem

        # 1. Render Jinja2 in Markdown
        rendered_md = self.render_markdown(md_content, context)

        # 2. Convert Markdown to LaTeX snippet
        latex_snippet = self.md_to_latex(rendered_md)
        # Ensure page breaks between chapters are preserved as LaTeX commands
        latex_snippet = latex_snippet.replace(r"PB\_MARKER", r"\newpage")

        # 3. Render the full LaTeX document
        context['content'] = latex_snippet
        full_latex = self.env.get_template(template_name).render(**context)

        # 4. Save temporary LaTeX file
        temp_tex = Path(f"{temp_prefix}.temp.tex")
        with open(temp_tex, 'w', encoding='utf-8') as f:
            f.write(full_latex)

        # 5. Compile to PDF (direct xelatex call)
        initial_pdf = Path(f"{temp_prefix}.temp.pdf")
        try:
            # We run xelatex twice to ensure TOC and metadata are correct
            for _ in range(2):
                result = subprocess.run(
                    ['xelatex', '-interaction=nonstopmode', str(temp_tex)],
                    capture_output=True,
                    text=True,
                    encoding='utf-8',
                    cwd=str(Path.cwd())
                )
                # XeLaTeX sometimes returns non-zero for warnings or minor issues
                # We check if the PDF was actually created
                if not initial_pdf.exists() and result.returncode != 0:
                    raise Exception(f"XeLaTeX error: {result.stderr}\nSTDOUT: {result.stdout}")

            if not initial_pdf.exists():
                raise Exception("XeLaTeX failed to produce a PDF file.")

            # 6. If non-safe, rasterize and apply image-based watermark
            if non_safe:
                WatermarkManager.rasterize_and_watermark(str(initial_pdf), str(output_path), recipient=context.get('recipient'))
            else:
                # Move to final destination
                if output_path.exists():
                    output_pdf_file = Path(output_path)
                    output_pdf_file.unlink()
                initial_pdf.rename(output_path)

        finally:
            # Clean up temp files
            for ext in ['.temp.tex', '.temp.pdf', '.temp.log', '.temp.aux', '.temp.out', '.temp.toc']:
                f = Path(f"{temp_prefix}{ext}")
                if f.exists() and f != output_path:
                    try:
                        f.unlink()
                    except:
                        pass

        return str(output_path)
