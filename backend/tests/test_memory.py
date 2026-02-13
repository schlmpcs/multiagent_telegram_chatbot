import pytest
import os
import shutil
from backend.memory.stm_store import STMStore
from backend.memory.ltm_store import LTMStore
from backend.memory.memory_manager import MemoryManager

# Test STM
def test_stm_store():
    stm = STMStore(max_history=2)
    stm.add("sess1", "user", "hi")
    stm.add("sess1", "ai", "hello")
    stm.add("sess1", "user", "bye") # Should push out "hi"

    history = stm.get("sess1")
    assert len(history) == 2
    assert history[0]["content"] == "hello"
    assert history[1]["content"] == "bye"
    
    stm.clear("sess1")
    assert len(stm.get("sess1")) == 0

# Test LTM
@pytest.fixture
def temp_ltm_dir():
    dir_path = "backend/tests/temp_memory"
    if os.path.exists(dir_path):
        shutil.rmtree(dir_path)
    yield dir_path
    if os.path.exists(dir_path):
        shutil.rmtree(dir_path)

def test_ltm_store(temp_ltm_dir):
    ltm = LTMStore(data_dir=temp_ltm_dir)
    user_id = "user_123"
    
    ltm.save_fact(user_id, "User likes Python")
    facts = ltm.load(user_id)
    assert len(facts) == 1
    assert facts[0]["fact"] == "User likes Python"
    
    # Test deductive duplicate prevent
    ltm.save_fact(user_id, "User likes Python")
    assert len(ltm.load(user_id)) == 1

# Test Memory Manager Safety
def test_memory_safety():
    mm = MemoryManager()
    
    # Safe
    assert mm._is_safe("User is a developer") == True
    
    # Unsafe PII (Phone)
    assert mm._is_safe("My phone is 123-456-7890") == False
    
    # Unsafe PII (Email)
    assert mm._is_safe("Email me at bob@example.com") == False
    
    # Unsafe Finance (6+ digits)
    assert mm._is_safe("Budget is 1000000 dollars") == False
