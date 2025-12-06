import sys, tarfile, os, difflib, re
from pathlib import Path

def main():
    today_archive = sys.argv[1]
    num_days_archive = sys.argv[2]
    temp_dir = sys.argv[3]
    num = sys.argv[4]

    try:
        with tarfile.open(today_archive, "r:gz") as tar1:
            tar1.extractall(path=temp_dir)
        # print(f"Successfully extracted '{today_archive}' to '{temp_dir}'")

        with tarfile.open(num_days_archive, "r:gz") as tar2:
            tar2.extractall(path=temp_dir)
        # print(f"Successfully extracted '{num_days_archive}' to '{temp_dir}'")

    except tarfile.ReadError as e:
        print(f"Error reading the tar.gz file: {e}", file=sys.stderr)
    except FileNotFoundError:
        print(f"Error: The file was not found.", file=sys.stderr)
    except Exception as e:
        print(f"An unexpected error occurred: {e}", file=sys.stderr)

    today_filename = os.path.basename(today_archive)  # removes directory
    today_clean_name = today_filename.replace('.tar.gz', '')  # removes .tar.gz
    today_directory = os.path.join(temp_dir, today_clean_name)

    num_days_filename = os.path.basename(num_days_archive)  # removes directory
    num_clean_name = num_days_filename.replace('.tar.gz', '')  # removes .tar.gz
    num_days_directory = os.path.join(temp_dir, num_clean_name) # path to extracted files

    list_of_files = compare_md_files(today_directory, num_days_directory, num)
    if list_of_files:
        print(f"{'='*60}")
        print('SUMMARY')
        print(f"{'='*60}")
        print(f'The following web pages have been modified in the last {num} days:')
        for file in list_of_files:
            print(file)
        print(f"{'='*60}")


def compare_md_files(dir1, dir2, num):
    list_of_files = []
    dir1 = Path(dir1)
    dir2 = Path(dir2)
    
    # Get all .md files from both directories
    files1 = {f.relative_to(dir1): f for f in dir1.rglob('*.md')}
    files2 = {f.relative_to(dir2): f for f in dir2.rglob('*.md')}
    
    all_files = set(files1.keys()) | set(files2.keys())
    diff_flag = False
    for file_rel in sorted(all_files):
        # print(f"\n{'='*60}")
        # print(f"Comparing: {file_rel}")
        # print(f"{'='*60}")

        file1 = files1.get(file_rel)
        file2 = files2.get(file_rel)
        
        if file1 and file2:
            # Both files exist
            title1 = ""
            title2 = ""

            with open(file1, 'r', encoding='utf-8') as f1, \
                 open(file2, 'r', encoding='utf-8') as f2:
                
                lines1 = f1.readlines()
                lines2 = f2.readlines()

                pattern = re.compile(r'<!--\s*(.*?)\s*-->')
                match = re.search(pattern, lines1[0])
                if match:
                    title1 = match.group(1)
                match = re.search(pattern, lines2[0])
                if match:
                    title2 = match.group(1)

            # print(f'title:{title1}, title2:{title2}')
            diff = difflib.unified_diff(
                lines1, lines2,
                fromfile=str(file1),
                tofile=str(file2),
                lineterm=''
            )
            
            diff_output = list(diff)
            if len(diff_output) > 0:
                diff_flag = True
                print(f"{'-'*60}")
                print('changes found')
                print(f"{'-'*60}")
                for line in diff_output:
                    print(line)
                
                if title1:
                    list_of_files.append(title1)
                elif title2:
                    list_of_files.append(title2)

        elif file1 and not file2:
            diff_flag = True
            print(f"File only in today_dir {dir1}: {file_rel}")

        elif file2 and not file1:
            diff_flag = True
            print(f"File only in ndays_dir {dir2}: {file_rel}")

    if not diff_flag:
        print(f"No changes in any web page content in the last {num} days.")
    return list_of_files


if __name__ == "__main__":
    main()