from config import (
    SFTP_HOST,
    SFTP_PORT,
    SFTP_USERNAME,
    SFTP_PASSWORD,
)

from services.sftp import SFTPClient


def main():

    client = SFTPClient(
        host=SFTP_HOST,
        port=SFTP_PORT,
        username=SFTP_USERNAME,
        password=SFTP_PASSWORD,
    )

    try:
        client.connect()

        print("Connected successfully")
   
        files = client.sftp.listdir(".")

        print("Remote files:")
        print(files)
    
        client.upload_file(
            "test_upload.csv",
            "/home/sftpuser/uploads/test_upload.csv"
        )

        print("Upload successful")
    
    finally:
        client.disconnect()
        
    

if __name__ == "__main__":
    main()