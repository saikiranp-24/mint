from pathlib import Path
import click
import shutil


__version__ = "0.1.1"


def shared_inputs(func):
    func = click.argument("folder")(func)
    return func


def _copy_template(template_path, base_dir):
    if base_dir.exists() and (not base_dir.is_dir() or any(base_dir.iterdir())):
        raise FileExistsError

    shutil.copytree(
        template_path,
        base_dir,
        ignore=shutil.ignore_patterns(".gitkeep"),
        dirs_exist_ok=True,
    )


@click.group()
@click.version_option(__version__, "--version", "-v", message="mint %(version)s")
def main():
    pass


@main.command()
@shared_inputs
def flask(folder):
    base_dir = Path.cwd() / folder

    try:
        template_path = Path(__file__).parent / "templates" / "flask" / "core"
        _copy_template(template_path, base_dir)
        tpl_file = Path(base_dir) / "app.py.tpl"
        if tpl_file.exists():
            tpl_file.rename(Path(base_dir) / "app.py")
    except FileExistsError:
        click.secho("Folder already exists", fg="red", bold=True)
        raise click.Abort()
    except Exception as e:
        click.secho(f"Error: {e}", fg="red", bold=True)
        shutil.rmtree(base_dir, ignore_errors=True)
        raise click.Abort()


@main.command()
@shared_inputs
@click.option("--number", "-n", type=int, default=1, help="Specify number of servlet objects in web.xml")
@click.option("--no-xml", is_flag=True, default=False, help="Opt out of generating web.xml")
@click.option("--index", is_flag=True, default=False, help="Generate index.html")
def servlet(folder, number, no_xml, index):
    base_dir = Path.cwd() / folder

    if no_xml and number != 1:
        raise click.UsageError("You cannot use --number/-n when --no-xml is passed.")

    if (number < 1):
        raise click.BadParameter("-n/--number should strictly be greater than or equal to 1", param_hint="--number")

    try:
        template_path = Path(__file__).parent / "templates" / "servlet" / "core"
        _copy_template(template_path, base_dir)

        if index:
           index_html = base_dir / "index.html"
           index_html.touch()

        if not no_xml:
            with open(Path(__file__).parent / "templates" / "servlet" / "extra" / "web.xml", "r") as f:
                web_xml = f.read()

            repeated_content = "\n".join([web_xml for i in range(number)]).strip()

            xml_content = f"<web-app>\n{repeated_content}\n</web-app>\n"

            with open(base_dir / "WEB-INF" / "web.xml", "w") as f:
                f.write(xml_content)

    except FileExistsError:
        click.secho("Folder already exists", fg="red", bold=True)
        raise click.Abort()
    except Exception as e:
        click.secho(f"Error: {e}", fg="red", bold=True)
        shutil.rmtree(base_dir, ignore_errors=True)
        raise click.Abort()


if __name__ == "__main__":
    main()
