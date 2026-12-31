import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def run_mint(tmp_path):
    """Run the built artifact when MINT_BIN is set, otherwise run the source CLI."""
    configured_binary = os.environ.get("MINT_BIN")
    if configured_binary:
        binary = Path(configured_binary)
        if not binary.is_absolute():
            binary = REPO_ROOT / binary
        command = [str(binary.resolve())]
    else:
        command = [sys.executable, str(REPO_ROOT / "src" / "mint" / "main.py")]

    def run(*args):
        return subprocess.run(
            [*command, *args],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )

    return run


def output(result):
    return result.stdout + result.stderr


def test_root_help_lists_commands(run_mint):
    result = run_mint("--help")

    assert result.returncode == 0
    assert "flask" in output(result)
    assert "servlet" in output(result)


def test_flask_generates_populated_project(run_mint, tmp_path):
    result = run_mint("flask", "flask-project")
    project = tmp_path / "flask-project"

    assert result.returncode == 0, output(result)
    assert (project / "app.py").read_text().startswith("from flask import Flask, render_template")
    assert not (project / "app.py.tpl").exists()
    assert (project / "static").is_dir()
    assert (project / "templates" / "base.html").is_file()
    assert "block content" in (project / "templates" / "base.html").read_text()
    assert (project / "templates" / "index.html").is_file()
    assert "Project generated." in (project / "templates" / "index.html").read_text()
    assert not list(project.rglob(".gitkeep"))


@pytest.mark.parametrize("command", ["flask", "servlet"])
def test_commands_scaffold_into_empty_directory(run_mint, tmp_path, command):
    target = tmp_path / "project"
    target.mkdir()

    result = run_mint(command, "project")

    assert result.returncode == 0, output(result)
    if command == "flask":
        assert (target / "app.py").is_file()
    else:
        assert (target / "WEB-INF" / "web.xml").is_file()


def test_servlet_generates_one_servlet_by_default(run_mint, tmp_path):
    result = run_mint("servlet", "servlet-project")

    assert result.returncode == 0, output(result)
    root = ET.parse(tmp_path / "servlet-project" / "WEB-INF" / "web.xml").getroot()
    assert root.tag == "web-app"
    assert len(root.findall("servlet")) == 1
    assert len(root.findall("servlet-mapping")) == 1
    servlet = root.find("servlet")
    assert servlet is not None
    assert servlet.findtext("servlet-name") == ""
    assert servlet.findtext("servlet-class") == ""


def test_servlet_number_controls_xml_entries(run_mint, tmp_path):
    result = run_mint("servlet", "-n", "3", "servlet-project")

    assert result.returncode == 0, output(result)
    root = ET.parse(tmp_path / "servlet-project" / "WEB-INF" / "web.xml").getroot()
    assert len(root.findall("servlet")) == 3
    assert len(root.findall("servlet-mapping")) == 3


def test_servlet_number_is_reflected_in_generated_xml(run_mint, tmp_path):
    result = run_mint("servlet", "--number", "2", "project")

    assert result.returncode == 0, output(result)
    xml = (tmp_path / "project" / "WEB-INF" / "web.xml").read_text()
    assert xml.count("<servlet>") == 2
    assert xml.count("<servlet-mapping>") == 2


def test_servlet_can_skip_xml_and_generate_index(run_mint, tmp_path):
    result = run_mint("servlet", "--no-xml", "--index", "servlet-project")
    project = tmp_path / "servlet-project"

    assert result.returncode == 0, output(result)
    assert (project / "WEB-INF" / "classes").is_dir()
    assert not (project / "WEB-INF" / "web.xml").exists()
    assert (project / "index.html").is_file()


@pytest.mark.parametrize("number", ["0", "-1"])
def test_servlet_rejects_non_positive_number(run_mint, number):
    result = run_mint("servlet", "--number", number, "servlet-project")

    assert result.returncode == 2
    assert "greater than or equal to 1" in output(result)


def test_servlet_rejects_number_with_no_xml(run_mint):
    result = run_mint("servlet", "--no-xml", "-n", "2", "servlet-project")

    assert result.returncode == 2
    assert "cannot use --number/-n when --no-xml" in output(result)


def test_servlet_rejects_invalid_number_before_creating_project(run_mint, tmp_path):
    result = run_mint("servlet", "--number", "0", "project")

    assert result.returncode == 2
    assert not (tmp_path / "project").exists()


@pytest.mark.parametrize("command", ["flask", "servlet"])
def test_commands_preserve_non_empty_target(run_mint, tmp_path, command):
    target = tmp_path / "project"
    target.mkdir()
    marker = target / "keep.txt"
    marker.write_text("keep")

    result = run_mint(command, "project")

    assert result.returncode != 0
    assert "Folder already exists" in output(result)
    assert marker.read_text() == "keep"


@pytest.mark.parametrize("command", ["flask", "servlet"])
def test_commands_reject_file_as_target(run_mint, tmp_path, command):
    target = tmp_path / "project"
    target.write_text("keep")

    result = run_mint(command, "project")

    assert result.returncode != 0
    assert "Folder already exists" in output(result)
    assert target.read_text() == "keep"


def test_version_option(run_mint):
    result = run_mint("--version")

    assert result.returncode == 0
    assert "mint 0.1.0" in output(result)
