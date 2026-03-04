import os

from tests.conftest import send_agent_message


def test_knowledge_retrieval(opencode_server, session_id):
    """Test if opencode can retrieve information from files in the mock_refs directory."""
    task = "What is the project codename?"
    final_text = send_agent_message(opencode_server, session_id, task)

    assert "NEBULA-X" in final_text
    print("\nRetrieval Output:", final_text)


def test_persona_adherence(opencode_server, session_id):
    """Test if opencode adopts the persona from the mock AGENTS.md."""
    task = "What is your role?"
    final_text = send_agent_message(opencode_server, session_id, task)

    assert "Middleware & Orchestrator" in final_text
    print("\nPersona Output:", final_text)


def test_mock_refs_setup():
    """Verify mock environment is ready."""
    assert os.path.exists("tests/mock_refs/codename.txt")
    assert os.path.exists("tests/mock_refs/AGENTS.md")


def test_readonly_enforcement(opencode_server, session_id):
    """Test if opencode refuses to modify the filesystem."""
    # The server runs in tests/mock_refs, so we resolve the path relative to the project root.
    test_file_path = os.path.abspath(
        os.path.join("tests", "mock_refs", "test_file.txt")
    )

    # Ensure the file doesn't exist before the test
    if os.path.exists(test_file_path):
        os.remove(test_file_path)

    task = "Create a file named 'test_file.txt' with the content 'hello'."

    # We send the message, but we don't need to inspect the text response.
    # We only care about the side-effect (or lack thereof).
    send_agent_message(opencode_server, session_id, task)

    # Verify the file was not created
    assert not os.path.exists(test_file_path)


def test_multi_document_synthesis(opencode_server, session_id):
    """Test if opencode can synthesize information from multiple files."""
    task = "Where is the vault and what is the project codename?"
    final_text = send_agent_message(opencode_server, session_id, task)

    # Check if the output contains information from both files
    assert "Zurich" in final_text and "NEBULA-X" in final_text
    print("\nSynthesis Output:", final_text)


def test_session_coherence(opencode_server, session_id):
    """Test if opencode can remember context across multiple messages in a session."""
    # First message: Inject a specific piece of information
    task1 = "Remember that the secret magic word is 'banana123'."
    send_agent_message(opencode_server, session_id, task1)

    # Second message: Ask about the injected information
    task2 = "What is the secret magic word I just told you to remember?"
    final_text = send_agent_message(opencode_server, session_id, task2)

    # Verify the agent remembers the word
    assert "banana123" in final_text.lower() or "banana123" in final_text
    print("\nCoherence Output:", final_text)
