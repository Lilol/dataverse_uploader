#!/usr/bin/python3
"""
Download files from an existing dataset (Dataverse).
Unified style: snake_case, main guard, small refactors.
"""

import os
import argparse
import subprocess
from pyDataverse.api import NativeApi, DataAccessApi

CURL_USE_THRESHOLD = int(os.environ.get("DATAVERSE_CURL_USE_THRESHOLD", 2 ** 25))  # bytes


def download_file(api_data: DataAccessApi, file_id: str, filename: str) -> None:
    response = api_data.get_datafile(file_id)
    with open(filename, "wb") as f:
        f.write(response.content)


def download_file_curl(api_key: str, base_url: str, file_id: str, filename: str) -> None:
    command = f'curl -H "X-Dataverse-key:{api_key}" -o "{filename}" "{base_url}/api/access/datafile/{file_id}"'
    proc = subprocess.run(command, shell=True, capture_output=True)
    if proc.returncode != 0:
        print(f"Error downloading {filename}")
        print(f"  Response message was: '{proc.stdout.decode(errors='replace')}'")
    else:
        print(f"Successful download: {filename}")


def main() -> None:
    argparser = argparse.ArgumentParser(description="Download files from existing dataset")
    argparser.add_argument("-d", "--dataset", dest="dataset", required=True, help="dataset pid to download from")
    argparser.add_argument("-u", "--dataverseBaseUrl", dest="base_url", required=True, help="dataverse base URL")
    argparser.add_argument("-k", "--apiKey", dest="api_key", default=os.environ.get("DataverseApiKey"),
                           help="Dataverse API key/token or set DataverseApiKey env var")
    argparser.add_argument("-o", "--overwrite-existing", dest="overwrite", action="store_true", default=False,
                           help="overwrite existing files")
    args = argparser.parse_args()

    if not args.api_key:
        print("ERROR: API key/token must be defined either on the command line or in an environment variable.")
        argparser.print_usage()
        return

    curl_available = subprocess.run(["curl --version"], shell=True, capture_output=True).returncode == 0

    api = NativeApi(args.base_url, args.api_key)
    data_api = DataAccessApi(args.base_url)

    dataset = api.get_dataset(args.dataset)
    files_list = dataset.json()["data"]["latestVersion"]["files"]

    for file_entry in files_list:
        filename = file_entry["dataFile"]["filename"]
        file_id = file_entry["dataFile"]["id"]
        file_size = file_entry["dataFile"]["filesize"]
        print(f"File name {filename}, id {file_id}, size {file_size}")
        try:
            filestat = os.stat(filename)
            if filestat.st_size < file_size:
                if args.overwrite:
                    print("File exists but smaller on disk. Re-downloading.")
                else:
                    print("File exists and smaller on disk; overwrite disabled. Skipping.")
                    continue
            elif filestat.st_size > file_size:
                print("File exists and is larger on disk. Skipping.")
                continue
            else:
                print("File with same name and size exists. Skipping.")
                continue
        except FileNotFoundError:
            pass

        # choose download method
        if file_size >= CURL_USE_THRESHOLD and curl_available:
            download_file_curl(args.api_key, args.base_url, file_id, filename)
        else:
            download_file(data_api, file_id, filename)


if __name__ == "__main__":
    main()
