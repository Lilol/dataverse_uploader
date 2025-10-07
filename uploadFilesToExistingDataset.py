#!/usr/bin/python3

import argparse
import json
import os
import time
from functools import partial
from os.path import join

from pyDataverse.api import NativeApi

from upload_uitilities import maximumRetryCount, errorFiles, totalErrors, vp, upload, root, \
    maximumWaitBetweenRetries
from zip_images import scan_and_zip

##### ARGUMENT PARSING BEGIN #####

_csv = partial(str.split, sep=',')  # partial function needed for parsing csv-typed arguments
argparser = argparse.ArgumentParser(description='Mass upload files to existing dataset in a Harvard Dataverse.',
                                    argument_default=[])
argparser.add_argument('-d', '--dataset', dest='dataset', required=True, help='Dataset pid to upload to.')
argparser.add_argument('-u', '--dataverseBaseUrl', dest='baseUrl', required=True,
                       help='Dataverse base URL to upload to.')
argparser.add_argument('-k', '--apiKey', dest='apiKey', default=os.environ.get('DataverseApiKey'),
                       help='Dataverse API key/token; you can also specify the DataverseApiKey environment variable instead.')
argparser.add_argument('-v', '--verbose', dest='verbosity', action='count', default=0, help='Verbosity level.')
argparser.add_argument('--description', dest='description', help='File description to set for all files.')
argparser.add_argument('--tags', dest='tags', type=_csv,
                       help='Comma delimited list of file tags (aka categories) to set for all files. Allowed values are usually: Documentation, Data, Code; however, custom tags are usually allowed')
# It seems that tabular tags cannot be currently uploaded through the API. Until this is fixed, I disabled this feature.
# argparser.add_argument('--tabularTags', dest ='tabularTags', type=_csv,
#                       help='Comma delimited list of tabular file tags to set for all files. Allowed values are usually: Geospatial, Time Series, Event, Network, Panel, Genomics, Survey')
argparser.add_argument("infile", nargs='+',
                       help='The name(s) of the file(s) to upload, with path. Relative path is preferable, as path in the command line will be stored in Dataverse as file path.')
args = argparser.parse_args()
api = NativeApi(args.baseUrl, args.apiKey)


##### INITIALIZATION BEGIN #####

if not args.apiKey:
    print("ERROR: API key/token must be defined either on the command line or in an environment variable.")
    exit(argparser.print_usage())

root = "D:\\NextCloud\\CloudDetection\\kepek\\png"
scan_and_zip(root, "D:\\work\\im", root, args, api)

##### MAIN LOOP FOR PROCESSING FILE UPLOADS BEGIN #####
# args.infile = os.listdir(args.infile[0])
args.infile = os.listdir(root)

for filename in args.infile:
    if len(fn) < 2 or fn[1] != "zip":
        continue
    if totalErrors > 0:
        time.sleep(
            0.1)  # there seems to be a bug in dataverse if files are uploaded to the same dataverse too rapidly.
        # A 0.1s delay seems to fix it -- mostly... We will only wait here if there was a previous error.
    # directoryLabel = os.path.dirname(filename)
    fn = filename.split(".")
    filesize = os.lstat(join(root, filename)).st_size
    fileMetadata = {"filename": filename, "directoryLabel": "total_sky_images"}
    fileMetadata = json.dumps(fileMetadata)
    vp(1, "File size: %d" % filesize)
    currentUploadErrors = 0
    uploadSuccess = False
    while not uploadSuccess:
        try:
            upload(filesize, join(root, filename), fileMetadata, args, api)
            uploadSuccess = True
        except NotImplementedError as e:
            print(e)
            continue
        except RuntimeError as e:
            currentUploadErrors += 1
            if currentUploadErrors > maximumRetryCount:
                errorFiles += 1
                break
            retryDelay = min(2 ** (currentUploadErrors - 1), maximumWaitBetweenRetries)
            print("Retrying upload of %s after waiting %d seconds." % (filename, retryDelay))
            time.sleep(retryDelay)


print()  # normal progress indicator needs a newline at the end
