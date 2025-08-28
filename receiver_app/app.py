# receiver_app/app.py

import os
import zipfile
import shutil
from flask import Flask, request, jsonify

# Initialize the Flask application
app = Flask(__name__)

# Define the base directory where received files will be stored.
# This should be a path on the 'receiver' system where you want to save transferred folders.
# IMPORTANT: For testing on a single system, this path should be DIFFERENT
# from any 'source' paths you will use in the sender.
# For example, create a folder like 'C:\received_files' or '/tmp/received_files'
# This path is where the receiver will deposit the unzipped content.
RECEIVE_BASE_DIR = os.path.join(os.getcwd(), "received_files_output")
# Ensure the base directory exists
os.makedirs(RECEIVE_BASE_DIR, exist_ok=True)
print(f"Receiver will save files to: {RECEIVE_BASE_DIR}")


@app.route('/receive_folder', methods=['POST'])
def receive_folder():
    """
    API endpoint to receive a zipped folder and destination path.
    The sender will send a zipped file and the intended destination path within the receiver's system.
    """
    print("Received a request to /receive_folder")

    # 1. Check if a file was sent in the request
    if 'file' not in request.files:
        print("No file part in the request.")
        return jsonify({"message": "No file part"}), 400

    received_file = request.files['file']

    # If the user does not select a file, the browser submits an empty file without a filename.
    if received_file.filename == '':
        print("No selected file.")
        return jsonify({"message": "No selected file"}), 400

    # 2. Get the target destination path from the form data
    # The 'destination_path_on_receiver' will tell the receiver where to put the unzipped folder.
    # It will be a relative path within the RECEIVE_BASE_DIR.
    destination_path_on_receiver = request.form.get('destination_path_on_receiver', '')
    if not destination_path_on_receiver:
        print("No destination_path_on_receiver provided.")
        return jsonify({"message": "destination_path_on_receiver not provided"}), 400

    # Construct the full absolute path where the folder will be unzipped.
    # It combines the base receiving directory with the user-specified relative path.
    target_unzip_path = os.path.join(RECEIVE_BASE_DIR, destination_path_on_receiver)
    print(f"Target unzip path: {target_unzip_path}")

    # Ensure the target directory for unzipping exists
    os.makedirs(target_unzip_path, exist_ok=True)

    # 3. Process the received file (which should be a .zip)
    if received_file:
        # Create a unique temporary path for the incoming zip file
        temp_zip_path = os.path.join(RECEIVE_BASE_DIR, "temp_received_folder.zip")
        try:
            # Save the incoming zip file to the temporary path
            received_file.save(temp_zip_path)
            print(f"Temporary zip file saved to: {temp_zip_path}")

            # 4. Unzip the received file into the target_unzip_path
            with zipfile.ZipFile(temp_zip_path, 'r') as zip_ref:
                # Extract all contents. This will create the original folder structure
                # inside the target_unzip_path.
                zip_ref.extractall(target_unzip_path)
            print(f"Folder unzipped to: {target_unzip_path}")

            # 5. Clean up the temporary zip file
            os.remove(temp_zip_path)
            print(f"Temporary zip file {temp_zip_path} removed.")

            return jsonify({"message": "Folder received and unzipped successfully", "received_at": target_unzip_path}), 200

        except zipfile.BadZipFile:
            # Handle cases where the received file is not a valid zip file
            print(f"Error: Received file is not a valid zip file: {received_file.filename}")
            if os.path.exists(temp_zip_path):
                os.remove(temp_zip_path) # Clean up partial downloads
            return jsonify({"message": "Received file is not a valid zip file"}), 400
        except Exception as e:
            # Catch any other unexpected errors during processing
            print(f"An error occurred: {e}")
            if os.path.exists(temp_zip_path):
                os.remove(temp_zip_path) # Clean up partial downloads
            return jsonify({"message": f"An error occurred: {str(e)}"}), 500

    return jsonify({"message": "Failed to receive or process folder"}), 500

if __name__ == '__main__':
    # When running on your local machine, the receiver will listen on localhost (127.0.0.1)
    # and port 5001. This port is chosen to be different from the sender (which will use 5000).
    print("Starting Receiver Flask app...")
    app.run(host='127.0.0.1', port=5001, debug=True)
    # debug=True allows for automatic reloading on code changes and provides more detailed error messages.
