#!/usr/bin/env python3
"""
Test script to verify Groq functionality
"""

import os
import sys

def test_imports():
    """Test if all required packages can be imported"""
    try:
        import groq
        print("✓ groq imported successfully")
        
        import langchain_groq
        print("✓ langchain_groq imported successfully")
        
        from langchain_groq import ChatGroq
        print("✓ ChatGroq imported successfully")
        
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False

def test_api_key():
    """Test if GROQ_API_KEY is set"""
    api_key = os.getenv("GROQ_API_KEY")
    if api_key:
        print(f"✓ GROQ_API_KEY is set (length: {len(api_key)})")
        return True
    else:
        print("✗ GROQ_API_KEY not found in environment variables")
        return False

def test_groq_client():
    """Test basic Groq client functionality"""
    try:
        import groq
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            print("✗ Cannot test Groq client without API key")
            return False
            
        client = groq.Groq(api_key=api_key)
        print("✓ Groq client created successfully")
        return True
    except Exception as e:
        print(f"✗ Error creating Groq client: {e}")
        return False

def main():
    print("Testing Groq Setup...")
    print("=" * 40)
    
    # Test imports
    imports_ok = test_imports()
    print()
    
    # Test API key
    api_key_ok = test_api_key()
    print()
    
    # Test client
    client_ok = test_groq_client()
    print()
    
    # Summary
    print("=" * 40)
    if imports_ok and api_key_ok and client_ok:
        print("✓ All tests passed! Groq is ready to use.")
        return 0
    else:
        print("✗ Some tests failed. Please check the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main()) 