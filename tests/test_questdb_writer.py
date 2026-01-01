import pytest
import asyncio
# from questdb_writer import QuestDBWriter

@pytest.mark.asyncio
async def test_writer_connects_and_sends():
    from questdb_writer import QuestDBWriter
    
    received_data = []

    async def handle_echo(reader, writer):
        while True:
            data = await reader.read(1024)
            if not data:
                break
            received_data.append(data.decode())
            writer.close()
            await writer.wait_closed()

    server = await asyncio.start_server(handle_echo, '127.0.0.1', 0)
    addr = server.sockets[0].getsockname()
    port = addr[1]

    async with server:
        asyncio.create_task(server.serve_forever())
        
        writer = QuestDBWriter(host='127.0.0.1', port=port)
        await writer.connect()
        
        # Test basic ILP line
        await writer.send_line("test_table", {"symbol": "BTC"}, {"price": 100.0}, timestamp=1234567890000)
        
        # Give server time to read
        await asyncio.sleep(0.1)
        
        await writer.close()

    assert len(received_data) > 0
    # Expected ILP format: measurement,tags fields timestamp
    # e.g. test_table,symbol=BTC price=100.0 1234567890000\n
    assert "test_table,symbol=BTC price=100.0 1234567890000\n" in received_data[0]

@pytest.mark.asyncio
async def test_writer_auto_connect():
    from questdb_writer import QuestDBWriter
    # Test that send connects if not connected
    
    received_data = []
    async def handle_echo(reader, writer):
        data = await reader.read(1024)
        received_data.append(data.decode())
        writer.close()

    server = await asyncio.start_server(handle_echo, '127.0.0.1', 0)
    port = server.sockets[0].getsockname()[1]

    async with server:
        asyncio.create_task(server.serve_forever())
        
        writer = QuestDBWriter(host='127.0.0.1', port=port)
        # Skip explicit connect
        await writer.send_line("auto_connect", {}, {"val": 1})
        await asyncio.sleep(0.1)
        await writer.close()

    assert "auto_connect val=1" in received_data[0]
