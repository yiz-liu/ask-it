import random
import subprocess
import time

import pytest
import requests


@pytest.fixture(scope="session")
def opencode_server():
    """Starts a headless opencode server for the test session."""
    port = random.randint(49152, 65535)
    base_url = f"http://localhost:{port}"

    server_process = subprocess.Popen(
        ["opencode", "serve", "--port", str(port)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd="tests/mock_refs",
    )

    # Wait for the server to be healthy
    retries = 5
    while retries > 0:
        try:
            response = requests.get(f"{base_url}/global/health", timeout=1)
            if response.status_code == 200 and response.json().get("healthy"):
                break
        except requests.ConnectionError:
            time.sleep(0.5)
            retries -= 1

    if retries == 0:
        stdout, stderr = server_process.communicate()
        pytest.fail(
            f"Failed to start opencode server. Stdout: {stdout}, Stderr: {stderr}"
        )

    yield base_url

    server_process.terminate()
    server_process.wait()


@pytest.fixture
def session_id(opencode_server):
    """Creates a session, yields its ID, and guarantees deletion afterward."""
    base_url = opencode_server
    response = requests.post(f"{base_url}/session", timeout=5)
    response.raise_for_status()  # Fail fast if session creation fails
    sid = response.json()["id"]

    yield sid

    # Cleanup: this code runs after the test, regardless of success or failure
    requests.delete(f"{base_url}/session/{sid}", timeout=5)


def send_agent_message(base_url, session_id, task):
    """Sends a task to the agent and returns the final text response."""
    payload = {
        "agent": "explore",
        "model": {"providerID": "opencode", "modelID": "big-pickle"},
        "parts": [{"type": "text", "text": task}],
    }
    msg_response = requests.post(
        f"{base_url}/session/{session_id}/message", json=payload, timeout=120
    )
    msg_response.raise_for_status()

    response_data = msg_response.json()
    final_text = None
    if "parts" in response_data and isinstance(response_data["parts"], list):
        for part in response_data["parts"]:
            if isinstance(part, dict) and part.get("type") == "text" and "text" in part:
                final_text = part["text"]
                break

    if final_text is None:
        pytest.fail("Could not find 'text' part in the agent's response.")

    return final_text
