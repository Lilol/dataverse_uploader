import os
import subprocess

from var_dump import var_dump


root = "D:\\NextCloud\\CloudDetection\\kepek\\png"

curlAvailable = subprocess.run(["curl --version"], shell=True, capture_output=True).returncode == 0
curlUseThreashold = int(os.environ.get('DataverseMassUploaderCurlUseThreshold', 2 ** 25)) *10
maximumRetryCount = int(os.environ.get('DataverseMassUploaderMaximumRetryCount', 10))
maximumWaitBetweenRetries = int(os.environ.get('DataverseMassUploaderMaximumWaitBetweenRetries', 60))
uploadedFiles = 0
errorFiles = 0
totalErrors = 0


def vp(level: int, str1: str, obj=None, args=None):
    if args.verbosity >= level:
        print(str1)
        if obj != None:
            var_dump(obj)


def print_progress():
    #	if args.verbosity==0
    #	print('.', end = "")
    print("Files uploaded: %d      Files failed to upload: %d       Total errors: %d" % (
    uploadedFiles, errorFiles, totalErrors), end='\r', flush=True)


def success(filename, response, args):
    global uploadedFiles
    vp(1, "Successful upload: %s" % filename, None, args)
    vp(2, "  Response message was: '%s'" % response, None, args)
    uploadedFiles += 1


def error(filename, responseString, response, args):
    global totalErrors
    print("\nError uploading %s" % filename)
    print("  Response message was: '%s'" % responseString)
    vp(3, "", response, args)
    totalErrors += 1
    raise RuntimeError()


def upload_with_curl(filename, fileMetadata, filesize, args):
    vp(1, "Size of %s is too big (%d bytes), uploading with curl." % (filename, filesize), None, args)
    command = 'curl -f -H "X-Dataverse-key:%s" -X POST -F "file=@%s" -F \'jsonData=%s\' "%s/api/datasets/:persistentId/add?persistentId=%s"' % (
        args.apiKey, filename, fileMetadata, args.baseUrl, args.dataset)
    vp(2, "runnning command:\n" + command, None, args)
    response = subprocess.run(command, shell=True, capture_output=True)
    vp(2, "response:", response, args)
    if response.returncode != 0:
        error(filename, response.stdout, response, args)
    else:
        success(filename, response.stdout, args)
    print_progress()


def upload_with_pydataverse(filename, fileMetadata, args, api):
    response = api.upload_datafile(args.dataset, filename, json_str=fileMetadata, is_pid=True)
    if response.status_code != 200:
        error(filename, response._content, response, args)
    else:
        success(filename, response._content, args)
    print_progress()


def upload(filesize, filename, fileMetadata, args, api):
    if filesize >= curlUseThreashold:
        if not curlAvailable:
            raise NotImplementedError(
                "ERROR: Not uploading %s: size is too big (%d bytes), but curl is unavailable." % (filename, filesize))
        upload_with_curl(filename, fileMetadata, filesize, args)
    else:
        upload_with_pydataverse(filename, fileMetadata, args, api)

