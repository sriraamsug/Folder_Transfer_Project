# sender_app/app.py

import os
import zipfile
import shutil
import requests
from flask import Flask, request, jsonify

# Initialize the Flask application
app = Flask(__name__)

# --- Configuration for the Receiver ---
# IMPORTANT: When running on two separate systems, replace '127.0.0.1' with the
# actual IP address or hostname of the machine running the receiver_app.
# Make sure the receiver_app is accessible from the sender_app's machine (e.g., no firewalls blocking).
RECEIVER_URL = "http://127.0.0.1:5001/receive_folder"
# -----------------------------------

@app.route('/transfer_folder', methods=['POST'])
def transfer_folder():
    """
    API endpoint to initiate the transfer of a folder.
    Accepts source_path and destination_path (on the receiver) in a JSON body.
    """
    print("Received a request to /transfer_folder")
    data = request.get_json()

    if not data:
        print("No JSON data provided.")
        return jsonify({"message": "Invalid JSON"}), 400

    source_path = data.get('source_path')
    destination_path_on_receiver = data.get('destination_path') # This is the target path on the receiver

    if not source_path:
        print("Missing source_path.")
        return jsonify({"message": "Missing 'source_path' in request body"}), 400
    if not destination_path_on_receiver:
        print("Missing destination_path.")
        return jsonify({"message": "Missing 'destination_path' in request body"}), 400

    # Ensure source_path is an absolute path for clarity and robustness
    # This means the user can provide a relative path, but we'll convert it to absolute
    # for the file system operations.
    source_path = os.path.abspath(source_path)

    # Validate if the source_path exists and is a directory
    if not os.path.exists(source_path):
        print(f"Source path does not exist: {source_path}")
        return jsonify({"message": f"Source path does not exist: {source_path}"}), 404
    if not os.path.isdir(source_path):
        print(f"Source path is not a directory: {source_path}")
        return jsonify({"message": f"Source path is not a directory: {source_path}"}), 400

    # Create a temporary directory to store the zip file before sending
    temp_dir = os.path.join(os.getcwd(), "temp_sender_zips")
    os.makedirs(temp_dir, exist_ok=True)

    # Define the path for the temporary zip file
    # We use os.path.basename to get the name of the folder being zipped (e.g., 'my_documents')
    # and append '.zip' to it.
    folder_name = os.path.basename(source_path)
    temp_zip_filepath = os.path.join(temp_dir, f"{folder_name}.zip")

    try:
        # 1. Zip the source folder
        # 'base_dir' is the directory to start zipping from.
        # 'archive_name' is the name of the zip file itself (e.g., 'my_documents.zip').
        # 'root_dir' is the directory that will be the root of the archive (e.g., the parent of 'my_documents').
        print(f"Zipping folder: {source_path} to {temp_zip_filepath}")
        shutil.make_archive(
            base_name=os.path.splitext(temp_zip_filepath)[0], # Path without .zip extension
            format='zip',
            root_dir=os.path.dirname(source_path), # Parent directory of the source folder
            base_dir=folder_name # The folder itself within the parent directory
        )
        print("Folder zipped successfully.")

        # 2. Open the zipped file and prepare for sending
        with open(temp_zip_filepath, 'rb') as f:
            files = {'file': (f"{folder_name}.zip", f, 'application/zip')}
            # The 'destination_path_on_receiver' is sent as form data
            data_payload = {'destination_path_on_receiver': destination_path_on_receiver}

            # 3. Send the zipped file and destination path to the receiver
            print(f"Sending zipped folder to receiver at {RECEIVER_URL}")
            response = requests.post(RECEIVER_URL, files=files, data=data_payload)

        # 4. Handle the response from the receiver
        if response.status_code == 200:
            receiver_message = response.json()
            print(f"Receiver response: {receiver_message}")
            return jsonify({"message": "Transfer initiated successfully", "receiver_response": receiver_message}), 200
        else:
            print(f"Error from receiver: {response.status_code} - {response.text}")
            return jsonify({"message": "Failed to transfer folder", "receiver_error": response.text}), response.status_code

    except FileNotFoundError:
        print(f"Error: Source path not found: {source_path}")
        return jsonify({"message": f"Source path not found: {source_path}"}), 404
    except requests.exceptions.ConnectionError as e:
        print(f"Network error connecting to receiver: {e}")
        return jsonify({"message": f"Could not connect to receiver. Is receiver app running and accessible? Error: {str(e)}"}), 503
    except Exception as e:
        print(f"An unexpected error occurred during transfer: {e}")
        return jsonify({"message": f"An unexpected error occurred: {str(e)}"}), 500
    finally:
        # 5. Clean up the temporary zip file and directory on the sender side
        if os.path.exists(temp_zip_filepath):
            os.remove(temp_zip_filepath)
            print(f"Temporary zip file {temp_zip_filepath} removed.")
        if os.path.exists(temp_dir) and not os.listdir(temp_dir): # Remove if empty
            os.rmdir(temp_dir)
            print(f"Temporary directory {temp_dir} removed.")


if __name__ == '__main__':
    # When running on your local machine, the sender will listen on localhost (127.0.0.1)
    # and port 5000 (default Flask port).
    print("Starting Sender Flask app...")
    app.run(host='127.0.0.1', port=5000, debug=True)