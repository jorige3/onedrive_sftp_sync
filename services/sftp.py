import paramiko


class SFTPClient:
    def __init__(
        self,
        host,
        port,
        username,
        password,
    ):
        self.host = host
        self.port = port
        self.username = username
        self.password = password

        self.transport = None
        self.sftp = None

    def connect(self):
        self.transport = paramiko.Transport(
            (self.host, self.port)
        )

        self.transport.connect(
            username=self.username,
            password=self.password,
        )

        self.sftp = paramiko.SFTPClient.from_transport(
            self.transport
        )

    def upload_file(
        self,
        local_path,
        remote_path,
    ):
        self.sftp.put(
            local_path,
            remote_path,
        )

    def disconnect(self):
        if self.sftp:
            self.sftp.close()

        if self.transport:
            self.transport.close()
            
    def file_exists(self, remote_path):

        try:
            self.sftp.stat(remote_path)
            return True

        except FileNotFoundError:
            return False