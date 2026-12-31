from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import time,wave,io
root=Path(__file__).parent
with wave.open(str(root/'owl.wav')) as owl, wave.open(str(root/'forest.wav')) as forest:
    assert owl.getframerate()==forest.getframerate()==48000 and owl.getsampwidth()==4 and forest.getsampwidth()==2
    raw=owl.readframes(owl.getnframes())
    mono=bytearray(len(raw)//2)
    mono[::2]=raw[2::4];mono[1::2]=raw[3::4]
    content=io.BytesIO()
    with wave.open(content,'wb') as out:
        out.setparams(forest.getparams());out.writeframes(bytes(mono)*2+forest.readframes(forest.getnframes()))
    wav=content.getvalue()
class Stream(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/owl.wav':self.send_error(404);return
        self.send_response(200);self.send_header('Content-Type','audio/wav');self.send_header('Content-Length',str(len(wav)));self.end_headers()
        start=time.monotonic()
        try:
            for i in range(0,len(wav),4800):
                self.wfile.write(wav[i:i+4800]);time.sleep(max(0,start+(i+4800)/96000-time.monotonic()))
        except (BrokenPipeError,ConnectionResetError):pass
if __name__=='__main__':ThreadingHTTPServer(('0.0.0.0',8000),Stream).serve_forever()
