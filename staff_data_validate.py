import pandas
from pandas.api.types import is_numeric_dtype, is_string_dtype

def validate_staff_data(path_to_file):

    # 1. Load file
    try:
        csvFile = pandas.read_csv(path_to_file)

        # Convert hours to datetime.time
        csvFile['turno_inicio'] = pandas.to_datetime(csvFile['turno_inicio'], format='%H:%M', errors='coerce').dt.time
        csvFile['turno_fim'] = pandas.to_datetime(csvFile['turno_fim'], format='%H:%M', errors='coerce').dt.time
        
        # Convert boolean strings to bool
        csvFile['permite_horas_extra'] = csvFile['permite_horas_extra'].astype(str).str.lower().map({'true': True, 'false': False})

        # Convert velocidade_relativa to numeric
        csvFile['velocidade_relativa'] = pandas.to_numeric(csvFile['velocidade_relativa'], errors='coerce')

        if csvFile.empty:
            print("File is empty!")
            return None

        print(f"File loaded successfully: {len(csvFile)} rows")

    except FileNotFoundError:
        print("No file found, please check path")
        return None
    except Exception as e:
        print(f"Error reading file: {e}")
        return None

    # 2. Check columns exist
    expected_columns = [
        'id','nome','turno_inicio','turno_fim','max_horas_turno',
        'permite_horas_extra','custo_hora','custo_hora_extra',
        'skills','andares_cobertos','velocidade_relativa'
    ]
    missing_columns = [col for col in expected_columns if col not in csvFile.columns]

    if missing_columns:
        print("Missing columns:")
        for col in missing_columns:
            print(f"   - {col}")
        return None

    print("Every column exists!")

    # 3. Validate data types
    validations = [
        (is_numeric_dtype(csvFile['id']), "ID"),
        (is_string_dtype(csvFile['nome']), "Nome"),
        (csvFile['turno_inicio'].notna().all(), "Turno Início"),
        (csvFile['turno_fim'].notna().all(), "Turno Fim"),
        (is_numeric_dtype(csvFile['max_horas_turno']), "Max Horas Turno"),
        (csvFile['permite_horas_extra'].isin([True, False]).all(), "Permite Horas Extra"),
        (is_numeric_dtype(csvFile['custo_hora']), "Custo Hora"),
        (is_numeric_dtype(csvFile['custo_hora_extra']), "Custo Hora Extra"),
        (is_string_dtype(csvFile['skills']), "Skills"),
        (is_string_dtype(csvFile['andares_cobertos']), "Andares Cobertos"),
        (is_numeric_dtype(csvFile['velocidade_relativa']), "Velocidade Relativa")
    ]

    for is_valid, column_name in validations:
        if is_valid:
            print(f"{column_name} validated!")
        else:
            print(f"Check {column_name} data type")

    return csvFile

staff_df = validate_staff_data('employees.csv')
if staff_df is not None:
    print("Ready to proceed!")
