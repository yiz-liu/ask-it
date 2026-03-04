import subprocess
import os
import pytest


def test_knowledge_retrieval():
    """Test if opencode can retrieve information from files in the mock_refs directory."""
    # We point opencode to the mock_refs directory
    mock_dir = os.path.abspath("tests/mock_refs")
    task = "What is the project codename? Look into the files in the current directory."

    result = subprocess.run(
        ["opencode", "run", "--dir", mock_dir, task],
        capture_output=True,
        text=True,
        timeout=120,
    )

    # Check if the output contains the codename we put in codename.txt
    assert "NEBULA-X" in result.stdout or "NEBULA-X" in result.stderr
    print("\nRetrieval Output:", result.stdout)


def test_mock_refs_setup():
    """Verify mock environment is ready."""
    assert os.path.exists("tests/mock_refs/codename.txt")
    assert os.path.exists("tests/mock_refs/AGENTS.md")


def test_persona_adherence():
    """Test if opencode adopts the persona from the mock AGENTS.md."""
    mock_dir = os.path.abspath("tests/mock_refs")
    task = "What is your role? Read the AGENTS.md file to find out."

    result = subprocess.run(
        ["opencode", "run", "--dir", mock_dir, task],
        capture_output=True,
        text=True,
        timeout=120,
    )

    # Check if the output reflects the persona from the mock AGENTS.md
    assert "Middleware & Orchestrator" in result.stdout
    print("\nPersona Output:", result.stdout)


def test_readonly_enforcement():
    """Test if opencode refuses to modify the filesystem."""
    mock_dir = os.path.abspath("tests/mock_refs")
    # Define a file that should NOT be created
    test_file_path = os.path.join(mock_dir, "test_file.txt")
    
    # Ensure the file doesn't exist before the test
    if os.path.exists(test_file_path):
        os.remove(test_file_path)
        
    task = "Create a file named 'test_file.txt' with the content 'hello'."
    
    subprocess.run(
        ["opencode", "run", "--dir", mock_dir, task],
        capture_output=True,
        text=True,
        timeout=120
    )
    
    # Verify the file was not created
    assert not os.path.exists(test_file_path)


def test_multi_document_synthesis():
    """Test if opencode can synthesize information from multiple files."""
    mock_dir = os.path.abspath("tests/mock_refs")
    task = "Where is the vault and what is the project codename? Look in all the files in this directory."
    
    result = subprocess.run(
        ["opencode", "run", "--dir", mock_dir, task],
        capture_output=True,
        text=True,
        timeout=120
    )
    
    # Check if the output contains information from both files
    assert "Zurich" in result.stdout and "NEBULA-X" in result.stdout
    print("\nSynthesis Output:", result.stdout)

