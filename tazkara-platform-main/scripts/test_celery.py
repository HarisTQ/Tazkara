#!/usr/bin/env python3
"""
Test script for Celery transcription workers.

Usage:
    # First start Redis and Celery worker:
    # Terminal 1: redis-server
    # Terminal 2: celery -A app.workers.celery_app worker --loglevel=info

    # Then run this test:
    python scripts/test_celery.py
"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv  # noqa: E402

load_dotenv()

import time  # noqa: E402


def test_celery_connection():
    """Test if Celery can connect to Redis."""
    print("=" * 60)
    print("TEST 1: Celery Connection")
    print("=" * 60)

    try:
        from app.workers.celery_app import celery_app

        # Check if we can ping the broker
        inspector = celery_app.control.inspect()
        active = inspector.active()

        if active is None:
            print("❌ No workers found!")
            print("   Make sure Celery worker is running:")
            print("   celery -A app.workers.celery_app worker --loglevel=info")
            return False

        print("✅ Connected to Redis!")
        print(f"✅ Found {len(active)} worker(s):")
        for worker_name, tasks in active.items():
            print(f"   - {worker_name}: {len(tasks)} active tasks")

        return True

    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False


def test_simple_task():
    """Test a simple Celery task."""
    print("\n" + "=" * 60)
    print("TEST 2: Simple Task Execution")
    print("=" * 60)

    try:
        from app.workers.celery_app import celery_app

        # Create a simple test task
        @celery_app.task
        def add(x, y):
            return x + y

        # Queue the task
        print("Queuing task: add(4, 4)")
        result = add.delay(4, 4)

        print(f"Task ID: {result.id}")
        print("Waiting for result...")

        # Wait for result (timeout 10 seconds)
        value = result.get(timeout=10)

        print(f"✅ Result: {value}")
        return True

    except Exception as e:
        print(f"❌ Task failed: {e}")
        return False


def test_transcription_task():
    """Test the transcription task (mock)."""
    print("\n" + "=" * 60)
    print("TEST 3: Transcription Task (Mock)")
    print("=" * 60)

    try:
        from app.workers.tasks.celery_transcription import transcribe_chunk

        # Create mock data
        mock_data = {
            "chunk_id": "test-chunk-123",
            "recording_id": "test-recording-456",
            "session_id": "test-session-789",
            "file_url": "https://example.com/test.m4a",  # Won't actually download
            "provider": "openai",
        }

        print("Task: transcribe_chunk")
        print(f"Mock data: {mock_data}")
        print("\n⚠️  This will fail because file_url is fake.")
        print("   But it proves the task is queued correctly!")

        # Queue the task
        result = transcribe_chunk.delay(**mock_data)
        print("\n✅ Task queued successfully!")
        print(f"   Task ID: {result.id}")
        print(f"   Status: {result.status}")

        # Don't wait for result (it will fail)
        print("\n   Check Celery worker logs for task execution.")

        return True

    except Exception as e:
        print(f"❌ Failed to queue task: {e}")
        return False


def test_redis_pubsub():
    """Test Redis Pub/Sub."""
    print("\n" + "=" * 60)
    print("TEST 4: Redis Pub/Sub")
    print("=" * 60)

    try:
        import redis

        from app.core.config import settings

        client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)

        # Test publish
        channel = "test:channel"
        message = "Hello from test!"

        # Create subscriber in separate thread
        import threading

        received = []

        def subscriber():
            pubsub = client.pubsub()
            pubsub.subscribe(channel)
            for msg in pubsub.listen():
                if msg["type"] == "message":
                    received.append(msg["data"])
                    break

        thread = threading.Thread(target=subscriber)
        thread.start()

        # Give subscriber time to connect
        time.sleep(0.5)

        # Publish message
        print(f"Publishing to '{channel}': {message}")
        client.publish(channel, message)

        # Wait for subscriber
        thread.join(timeout=2)

        if received:
            print(f"✅ Received: {received[0]}")
            return True
        else:
            print("❌ No message received")
            return False

    except Exception as e:
        print(f"❌ Pub/Sub failed: {e}")
        return False


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("        CELERY TESTING SUITE")
    print("=" * 60)
    print("\nMake sure these are running:")
    print("  1. Redis: redis-server (or docker-compose up redis)")
    print("  2. Celery: celery -A app.workers.celery_app worker --loglevel=info")
    print("\n")

    results = {
        "Connection": test_celery_connection(),
        "Simple Task": test_simple_task(),
        "Transcription Task": test_transcription_task(),
        "Redis Pub/Sub": test_redis_pubsub(),
    }

    print("\n" + "=" * 60)
    print("        SUMMARY")
    print("=" * 60)

    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {test_name}: {status}")

    total_passed = sum(results.values())
    total_tests = len(results)
    print(f"\n  Total: {total_passed}/{total_tests} tests passed")
    print("=" * 60)


if __name__ == "__main__":
    main()
