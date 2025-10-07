import json
import os
import zipfile
import time

from upload_uitilities import maximumRetryCount, maximumWaitBetweenRetries, vp, upload

max_file_count = 1000
zip_count = 0
files_so_far = 0
zip_file = None


def upload_zip_file(filename, args, api):
    # subdir = subdir.replace('\\', '//')
    fileMetadata = {"filename": filename, "directoryLabel": f"total_sky_images"}
    fileMetadata = json.dumps(fileMetadata)
    filesize = os.lstat(filename).st_size
    vp(1, "File size: %d" % filesize, None, args)
    currentUploadErrors = 0
    uploadSuccess = False
    while not uploadSuccess:
        try:
            upload(filesize, filename, fileMetadata, args, api)
            uploadSuccess = True
        except NotImplementedError as e:
            print(e)
            continue
        except RuntimeError:
            continue
            # currentploadErrors += 1
            # if currentUploadErrors > maximumRetryCount:
            #     break
            # retryDelay = min(2 ** (currentUploadErrors - 1), maximumWaitBetweenRetries)
            # print("Retrying upload of %s after waiting %d seconds." % (filename, retryDelay))
            # time.sleep(retryDelay)


def scan_and_zip(root, output_path, path, args, api):
    global files_so_far, zip_count, zip_file

    for dir, subdirs, files in os.walk(path):
        for filename in files:
            if files_so_far % max_file_count == 0:
                if zip_file is not None:
                    zip_file.close()
                    print(f"File writing is done: {zip_file.filename}")
                    upload_zip_file(zip_file.filename, args, api)
                    try:
                        os.remove(zip_file.filename)
                    except PermissionError:
                        time.sleep(10)
                        try:
                            os.remove(zip_file.filename)
                        except PermissionError:
                            pass

                zip_file = zipfile.ZipFile(os.path.join(output_path, f"archive_{zip_count}.zip"), 'w')
                files_so_far = 0
                zip_count += 1

            orig_file_path = os.path.join(dir, filename)
            files_so_far += 1
            # zip_file.write(orig_file_path, os.path.join("total_sky_imagery", os.path.relpath(orig_file_path, root)))
            zip_file.write(orig_file_path, os.path.relpath(orig_file_path, root))

        for subdir in subdirs:
            scan_and_zip(root, output_path, os.path.join(root, subdir), args, api)


if __name__ == "__main__":
    scan_and_zip("D:\\NextCloud\\CloudDetection\\kepek\\png", "D:\\NextCloud\\CloudDetection\\kepek\\png")