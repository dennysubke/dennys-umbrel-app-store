import datetime, email.utils
from http.server import BaseHTTPRequestHandler, HTTPServer

stories = [
    ('Midnight sun on the Lofoten coast','An hour of orange light stretched into three. We left the village just after dinner, following a narrow path through the heather. By midnight the sea was so still that the fishing boats seemed to float in the sky.','Start from the old quay and climb gently past the sheep gate. From the ridge, look west for the narrow channel between the islands.'),
    ('A tiny observatory opens its doors','A brass telescope and a roof that slides away.','Neighbours pooled their spare time to build a hilltop observatory.'),
    ('Sketching the city from a riverboat','A pocket guide to drawing on the move.','Try a pencil first and add ink back on shore.'),
    ('Five quiet trails for a rainy Sunday','The forest path is soft underfoot.','Pack a warm flask and a spare pair of socks.'),
    ('The lighthouse keeper and the last ferry','A notebook from the harbor archive.','The final crossing used to leave at six.'),
    ('How to pack a bicycle for the sleeper train','Night trains are back on the coast.','Reserve space for a bike when buying a ticket.'),
    ('What the tide left behind','A short walk on the sand.','One shell is home to a family of tiny crabs.'),
    ('The orchard above the station','An afternoon among the apple trees.','Late apples are still ripening.'),
]
now=datetime.datetime.now(datetime.timezone.utc)
items=''.join(f'<item><title>{title}</title><link>http://192.0.2.9:8080/story/{i}</link><guid isPermaLink="false">field-{i}</guid><pubDate>{email.utils.format_datetime(now-datetime.timedelta(hours=i+1),usegmt=True)}</pubDate><description><![CDATA[<p>{first}</p><p>{second}</p>]]></description></item>' for i,(title,first,second) in enumerate(stories))
feed=f'<rss version="2.0"><channel><title>Field Notes</title><link>http://192.0.2.9:8080/</link><description>Dispatches from the north</description>{items}</channel></rss>'.encode()
class Feed(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ('/news.xml','/'):
            self.send_error(404);return
        self.send_response(200)
        self.send_header('Content-Type','application/rss+xml; charset=utf-8')
        self.send_header('Content-Length',str(len(feed)))
        self.end_headers();self.wfile.write(feed)
if __name__=='__main__':HTTPServer(('0.0.0.0',8080),Feed).serve_forever()
