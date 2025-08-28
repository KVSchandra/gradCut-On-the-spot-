import typer
from pathlib import Path
from app.db import Base, engine
from app.pipeline import process_file

app = typer.Typer(add_completion=False, no_args_is_help=True)

@app.command()
def initdb():
    Base.metadata.create_all(bind=engine)
    typer.echo("DB initialized.")

@app.command()
def run(input_path: str):
    out = process_file(input_path)
    typer.echo(f"All done! JSONL → {out}")

if __name__ == "__main__":
    app()
