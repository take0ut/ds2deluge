#!/usr/bin/env python3
"""
Test script for the Decent Sampler <-> Deluge converter
"""

import os
import sys
from pathlib import Path

# Add current directory to path to import the converter
sys.path.insert(0, str(Path(__file__).parent))

from ds_deluge_converter import Converter, DecentSamplerPreset, DelugeMultisample


def test_ds_to_deluge():
    """Test converting Decent Sampler to Deluge"""
    print("="*60)
    print("TEST 1: Decent Sampler → Deluge Conversion")
    print("="*60)
    
    input_file = Path("example_piano.dspreset")
    output_dir = Path("test_output/deluge")
    
    if not input_file.exists():
        print(f"❌ Test file not found: {input_file}")
        return False
    
    try:
        Converter.ds_to_deluge(input_file, output_dir)
        
        # Check if output was created
        output_xml = output_dir / "example_piano.XML"
        if output_xml.exists():
            print(f"\n✅ Test passed! Output created: {output_xml}")
            
            # Show a preview of the output
            print("\nPreview of generated XML:")
            print("-" * 40)
            with open(output_xml, 'r') as f:
                lines = f.readlines()[:20]  # First 20 lines
                for line in lines:
                    print(line.rstrip())
            print("-" * 40)
            return True
        else:
            print(f"\n❌ Test failed: Output file not created")
            return False
            
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_deluge_to_ds():
    """Test converting Deluge to Decent Sampler"""
    print("\n" + "="*60)
    print("TEST 2: Deluge → Decent Sampler Conversion")
    print("="*60)
    
    input_file = Path("example_deluge_synth.XML")
    output_dir = Path("test_output/ds")
    
    if not input_file.exists():
        print(f"❌ Test file not found: {input_file}")
        return False
    
    try:
        Converter.deluge_to_ds(input_file, output_dir)
        
        # Check if output was created
        output_preset = output_dir / "example_deluge_synth.dspreset"
        if output_preset.exists():
            print(f"\n✅ Test passed! Output created: {output_preset}")
            
            # Show a preview of the output
            print("\nPreview of generated preset:")
            print("-" * 40)
            with open(output_preset, 'r') as f:
                lines = f.readlines()[:25]  # First 25 lines
                for line in lines:
                    print(line.rstrip())
            print("-" * 40)
            return True
        else:
            print(f"\n❌ Test failed: Output file not created")
            return False
            
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_round_trip():
    """Test round-trip conversion: DS → Deluge → DS"""
    print("\n" + "="*60)
    print("TEST 3: Round-trip Conversion (DS → Deluge → DS)")
    print("="*60)
    
    # First conversion: DS to Deluge
    ds_input = Path("example_piano.dspreset")
    deluge_output_dir = Path("test_output/roundtrip/deluge")
    
    print("\nStep 1: Converting DS to Deluge...")
    Converter.ds_to_deluge(ds_input, deluge_output_dir)
    
    deluge_xml = deluge_output_dir / "example_piano.XML"
    if not deluge_xml.exists():
        print("❌ Round-trip test failed: Deluge XML not created")
        return False
    
    # Second conversion: Deluge back to DS
    ds_output_dir = Path("test_output/roundtrip/ds")
    
    print("\nStep 2: Converting Deluge back to DS...")
    Converter.deluge_to_ds(deluge_xml, ds_output_dir)
    
    ds_output = ds_output_dir / "example_piano.dspreset"
    if not ds_output.exists():
        print("❌ Round-trip test failed: DS preset not recreated")
        return False
    
    print(f"\n✅ Round-trip test passed!")
    print(f"   Original: {ds_input}")
    print(f"   Deluge:   {deluge_xml}")
    print(f"   Final:    {ds_output}")
    
    return True


def test_data_structures():
    """Test the data structure classes"""
    print("\n" + "="*60)
    print("TEST 4: Data Structure Classes")
    print("="*60)
    
    try:
        # Test DecentSamplerPreset
        print("\nTesting DecentSamplerPreset class...")
        ds = DecentSamplerPreset()
        ds.name = "Test Instrument"
        print(f"✅ Created DecentSamplerPreset: {ds.name}")
        
        # Test DelugeMultisample
        print("\nTesting DelugeMultisample class...")
        deluge = DelugeMultisample("Test Synth")
        deluge.add_sample_range(
            filename="SAMPLES/test.wav",
            range_top_note=72,
            transpose=12,
            cents=0
        )
        print(f"✅ Created DelugeMultisample with {len(deluge.sample_ranges)} sample range(s)")
        
        # Test XML generation
        print("\nTesting XML generation...")
        xml_elem = deluge.to_xml()
        print(f"✅ Generated XML element: <{xml_elem.tag}>")
        
        return True
        
    except Exception as e:
        print(f"❌ Data structure test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("RUNNING ALL TESTS")
    print("="*60 + "\n")
    
    results = []
    
    # Test 1: DS to Deluge
    results.append(("DS → Deluge", test_ds_to_deluge()))
    
    # Test 2: Deluge to DS
    results.append(("Deluge → DS", test_deluge_to_ds()))
    
    # Test 3: Round-trip
    results.append(("Round-trip", test_round_trip()))
    
    # Test 4: Data structures
    results.append(("Data Structures", test_data_structures()))
    
    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)
