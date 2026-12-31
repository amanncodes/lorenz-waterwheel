from app import app, socketio


def test_page_loads():
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert b"Lorenz waterwheel" in response.data


def test_server_streams_state():
    client = socketio.test_client(app)
    socketio.sleep(0.2)
    names = [message["name"] for message in client.get_received()]
    client.disconnect()
    assert "state" in names
