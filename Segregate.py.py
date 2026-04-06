import pandas as pd
import os

def segregate_cdr_files(file1, file2, offset_sec=1):
    # Column mapping
    mapping = {
        'F_CALLING_NUMBER': 'A_NUM',
        'F_CALLED_NUMBER': 'B_NUM',
        'F_DATE_TIME': 'DATE_TIME',
        'F_DURATION': 'DURATION',
        'F_POI_ID': 'POID'
    }
    
    # Check if files exist
    if not os.path.exists(file1) or not os.path.exists(file2):
        print(f"Error: Could not find {file1} or {file2}")
        return

    # Load and rename
    df1 = pd.read_csv(file1).rename(columns=mapping)
    df2 = pd.read_csv(file2).rename(columns=mapping)
    
    # Convert dates
    df1['DT_OBJ'] = pd.to_datetime(df1['DATE_TIME'], dayfirst=True)
    df2['DT_OBJ'] = pd.to_datetime(df2['DATE_TIME'], dayfirst=True)
    
    # 1. Exact Match
    exact = pd.merge(df1, df2, on=['A_NUM', 'B_NUM', 'DATE_TIME', 'DURATION', 'POID'], how='inner')
    exact_out = exact[['A_NUM', 'B_NUM', 'DATE_TIME', 'DURATION', 'POID']].drop_duplicates()
    exact_out.to_csv('Exact_Match_Result.csv', index=False)
    print("Success: Exact_Match_Result.csv created.")

    # Remove exact matches to find others
    m1 = pd.merge(df1, exact_out, on=['A_NUM', 'B_NUM', 'DATE_TIME', 'DURATION', 'POID'], how='left', indicator=True)
    df1_rem = df1[m1['_merge'] == 'left_only'].copy()
    m2 = pd.merge(df2, exact_out, on=['A_NUM', 'B_NUM', 'DATE_TIME', 'DURATION', 'POID'], how='left', indicator=True)
    df2_rem = df2[m2['_merge'] == 'left_only'].copy()

    # 2. Offset Match & Mismatches
    candidates = pd.merge(df1_rem, df2_rem, on=['A_NUM', 'B_NUM', 'DURATION', 'POID'], suffixes=('_1', '_2'))
    candidates['diff'] = (candidates['DT_OBJ_1'] - candidates['DT_OBJ_2']).dt.total_seconds().abs()
    
    # Offset Logic
    offset_df = candidates[(candidates['diff'] > 0) & (candidates['diff'] <= offset_sec)].copy()
    if not offset_df.empty:
        offset_df.insert(5, 'sep', '')
        with open('Offset_Match_Result.csv', 'w') as f:
            f.write('BSNL_CDR,,,,,,PRIVATE_CDR,,,,\n')
            offset_df.drop(columns=['DT_OBJ_1', 'DT_OBJ_2', 'diff']).to_csv(f, index=False)
        print("Success: Offset_Match_Result.csv created.")

    # 3. Not Matched (Datetime Mismatch Example)
    no_match = candidates[candidates['diff'] > offset_sec].copy()
    if not no_match.empty:
        no_match['DESCRIPTION'] = 'DATETIME MISMATCH'
        no_match.insert(5, 'sep', '')
        with open('Not_Matched_Result.csv', 'w') as f:
            f.write('OWN_CDR,,,,,,PRIVATE_CDR,,,,,\n')
            no_match.drop(columns=['DT_OBJ_1', 'DT_OBJ_2', 'diff']).to_csv(f, index=False)
        print("Success: Not_Matched_Result.csv created.")

# RUN SCRIPT (Matches your filenames exactly)
segregate_cdr_files('sample1.csv.csv', 'sample2.csv.csv', offset_sec=1)