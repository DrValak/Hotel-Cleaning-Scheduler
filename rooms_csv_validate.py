import pandas
from pandas.api.types import is_numeric_dtype, is_string_dtype, is_datetime64_any_dtype

def validate_complete_data(path_to_file):
    
    # 1. Load file
    try:
        csvFile = pandas.read_csv(path_to_file) # Load with Pandas
        csvFile['check_out_time'] = pandas.to_datetime(csvFile['check_out_time'], errors='coerce') # Convert from string to datetime, and deal with NaN errors
        
        if csvFile.empty: # Check if the file is empty
            print("File is empty!")
            return None
        
        print(f"File loaded successfully: {len(csvFile)} rows")
    
        # Check possible errors with the file    
    except FileNotFoundError:
        print("No file found, please check path")
        return None
    except Exception as e:
        print(f"Error reading file: {e}")
        return None
    
    # 2. Check columns exist
    expected_columns = ['room_number','floor','room_seq','room_type','estimated_clean_minutes','check_out_time','priority']
    missing_columns = [col for col in expected_columns if col not in csvFile.columns]
    
        # If there are missing columns, show them and exit program
    if missing_columns:
        print("Missing columns:")
        for col in missing_columns:
            print(f"   - {col}")
        return None
    
    print("Every column exists!")
    
    # 3. Validate data types
    validations = [
        (is_numeric_dtype(csvFile['room_number']), "Column 1"),
        (is_numeric_dtype(csvFile['floor']), "Column 2"),
        (is_numeric_dtype(csvFile['room_seq']), "Column 3"),
        (is_string_dtype(csvFile['room_type']), "Column 4"),
        (is_numeric_dtype(csvFile['estimated_clean_minutes']), "Column 5"),
        (is_datetime64_any_dtype(csvFile['check_out_time']), "Column 6"),
        (is_string_dtype(csvFile['priority']), "Column 7")
    ]
    
    for is_valid, column_name in validations:
        if is_valid:
            print(f"{column_name} validated!")
        else:
            print(f"Check {column_name} data type")
    
    return csvFile # For further evaluation

csvFile = validate_complete_data('rooms.csv')
if csvFile is not None:
    print("Ready to proceed!")