import json
import re

def convert_snippets_format(input_file, output_file):
    """
    Convert snippets: "str" to snippets: ["str"] in JSON file
    """
    # Read the JSON file
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    def convert_snippets_in_object(obj):
        """Recursively convert snippets format in nested objects"""
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key == "snippets" and isinstance(value, str):
                    # Convert string to list
                    obj[key] = [value]
                elif isinstance(value, (dict, list)):
                    convert_snippets_in_object(value)
        elif isinstance(obj, list):
            for item in obj:
                convert_snippets_in_object(item)
    
    # Convert all snippets
    convert_snippets_in_object(data)
    
    # Write the converted data back to file
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    
    print(f"✅ Converted {input_file} to {output_file}")

if __name__ == "__main__":
    input_file = "trial_sqa_output.json"
    output_file = "trial_sqa_output_converted.json"
    
    convert_snippets_format(input_file, output_file) 