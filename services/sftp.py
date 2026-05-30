import paramiko

class SFTPClient:

    def __init__(
        self,
        host,
        port,
        username,
        password
    ):
        self.host = host
        self.port = port
        self.username = username
        self.password = password

    def connect(self):

        transport = paramiko.Transport(
            (self.host, self.port)
        )

        transport.connect(
            username=self.username,
            password=self.password
        )

        self.sftp = paramiko.SFTPClient.from_transport(
            transport
        )

    def upload_file(
        self,
        local_path,
        remote_path
    ):
        self.sftp.put(
            local_path,
            remote_path
        )

    def disconnect(self):
        self.sftp.close()