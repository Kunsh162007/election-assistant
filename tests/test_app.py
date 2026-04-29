import pytest
import json
import time
from unittest.mock import MagicMock, patch
from app import app, rate_limits, check_rate_limit, RATE_LIMIT_WINDOW, RATE_LIMIT_MAX

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_index_route(client):
    """Test that the index page loads correctly."""
    response = client.get('/')
    assert response.status_code == 200
    assert b"ElectoGuide" in response.data

def test_health_route(client):
    """Test the health check endpoint."""
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'ok'

def test_quiz_result_route(client):
    """Test the quiz result generation logic."""
    payload = {
        "answers": {
            "registered": "no",
            "voter_id": "no",
            "constituency": "no",
            "voted_before": "no",
            "evm_knowledge": "no",
            "rights_awareness": "no"
        }
    }
    response = client.post('/api/quiz-result', 
                           data=json.dumps(payload),
                           content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['readiness'] == 0
    assert data['status'] == 'needs_prep'
    assert len(data['actions']) > 0

@patch('app.get_model')
def test_chat_api_success(mock_get_model, client):
    """Test successful chat interaction with mocked Gemini."""
    # Mock model and response
    mock_model = MagicMock()
    mock_chat = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "Hello! I am ElectoGuide."
    
    mock_chat.send_message.return_value = mock_response
    mock_model.start_chat.return_value = mock_chat
    mock_get_model.return_value = mock_model
    
    # We also need to mock the API key check since it's used in the route
    with patch('app.GEMINI_API_KEY', 'fake_key'):
        payload = {"message": "How do I register?", "session_id": "test_session"}
        response = client.post('/api/chat', 
                               data=json.dumps(payload),
                               content_type='application/json')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['response'] == "Hello! I am ElectoGuide."

def test_chat_api_no_message(client):
    """Test chat API with empty message."""
    payload = {"message": ""}
    response = client.post('/api/chat', 
                           data=json.dumps(payload),
                           content_type='application/json')
    assert response.status_code == 400

def test_clear_chat(client):
    """Test clearing chat session."""
    payload = {"session_id": "test_session"}
    response = client.post('/api/clear', 
                           data=json.dumps(payload),
                           content_type='application/json')
    assert response.status_code == 200
    assert json.loads(response.data)['status'] == 'cleared'

def test_get_quick_topics(client):
    """Test getting quick topics."""
    response = client.get('/api/quick-topics')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert isinstance(data, list)
    assert len(data) > 0

def test_get_timeline(client):
    """Test getting timeline."""
    response = client.get('/api/timeline')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert isinstance(data, list)
    assert len(data) > 0

def test_rate_limit():
    """Test rate limiting logic."""
    ip = "192.168.1.1"
    rate_limits.clear()
    
    # Should allow up to RATE_LIMIT_MAX requests
    for _ in range(RATE_LIMIT_MAX):
        assert check_rate_limit(ip) is True
        
    # The next one should fail
    assert check_rate_limit(ip) is False

