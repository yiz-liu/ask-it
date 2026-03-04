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
        timeout=120
    )
    
    # Check if the output contains the codename we put in codename.txt
    assert "NEBULA-X" in result.stdout or "NEBULA-X" in result.stderr
    print("\nRetrieval Output:", result.stdout)

def test_mock_refs_setup():
    """Verify mock environment is ready."""
    assert os.path.exists("tests/mock_refs/codename.txt")
    assert os.path.exists("tests/mock_refs/AGENTS.md")
