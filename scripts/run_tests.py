#!/usr/bin/env python3
"""Test runner script with coverage reporting"""

import subprocess
import sys
import os

def run_tests():
    """Run the complete test suite with coverage"""
    print("Running test suite...")

    # Set environment for testing
    env = os.environ.copy()
    env['DATABASE_URL'] = 'sqlite:///./test.db'  # Use SQLite for tests
    env['OPENAI_API_KEY'] = 'test-key'  # Mock API key

    # Run pytest with coverage
    cmd = [
        sys.executable, '-m', 'pytest',
        'tests/',
        '-v',
        '--cov=src',
        '--cov-report=html',
        '--cov-report=term-missing',
        '--tb=short'
    ]

    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)

        print("STDOUT:")
        print(result.stdout)

        if result.stderr:
            print("STDERR:")
            print(result.stderr)

        print(f"\nReturn code: {result.returncode}")

        if result.returncode == 0:
            print("✅ All tests passed!")
            return True
        else:
            print("❌ Some tests failed!")
            return False

    except Exception as e:
        print(f"Error running tests: {e}")
        return False

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)