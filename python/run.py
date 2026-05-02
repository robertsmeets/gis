from flask import Flask, request
import psycopg2
from psycopg2 import sql, OperationalError, Error
import struct
import zlib
from typing import BinaryIO, List, Tuple
from PIL import Image, ImageDraw

app = Flask(__name__)

def fetch_query(connection, query, params=None):
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            results = cursor.fetchall()
            return results
    except Error as e:
        print(f"❌ Error fetching data: {e}")
        return []

@app.route('/map')
def hello():
    args = request.args
    x = args.get("x")
    y = args.get("y")
    scale = args.get("scale")
    width = args.get("width")
    height = args.get("height")
    if x == None:
        x = 51.3 + (51.6 - 51.3) / 2
    if y == None:
        y = 35.6 + (35.8 - 35.6) / 2
    if width == None:
        width = 800
    if height == None:
        height = 600
    if scale == None:
        scale = 0.001
    ppi = 82 # pixels per inch on avg monitor
    half_rwidth = width / ppi
    half_rheight = height / ppi
    xmin = x - half_rwidth
    ymin = y - half_rheight
    xmax = x + half_rwidth
    ymax = y + half_rheight
    white = (255, 255, 255)
    green = (0,128,0)
    # PIL create an empty image and draw object to draw on
    # memory only, not visible
    image1 = Image.new("RGB", (width, height), white)
    draw = ImageDraw.Draw(image1)
    if conn:
        select_query = "SELECT ST_X(geom) as X, ST_Y(geom) as Y FROM mypoints WHERE geom && ST_MakeEnvelope("+str(xmin)+", "+str(ymin)+", "+str(xmax)+", "+str(ymax)+", 4326);"
        rows = fetch_query(conn, select_query)
        for row in rows:
            x = row[0]
            y = row[1]
            print("x = ", x, "y = ",y)
            #
            # draw this thing as an icon on the canvas
            #
            px = width * (x - xmin)/(xmax-xmin)
            py = height * (y - ymin)/(ymax-ymin)
            print("xmin = ", xmin, "ymin = ",ymin)
            print("px = ", px, "ry = ",py)
            with Image.open("images/house.png") as img1:
                img1_bitmap = img1.convert("L")
                draw.bitmap((px,py), img1_bitmap, fill=(255,0,0))
    filename = "images/test.png"
    image1.save(filename)
    image_name = "test.png"
    im = open('images/' + image_name, 'rb').read()
    return(im)

def create_connection(db_name, db_user="postgres", db_password="postgres", db_host="localhost", db_port="5432"):
    try:
        conn = psycopg2.connect(
            dbname=db_name,
            user=db_user,
            password=db_password,
            host=db_host,
            port=db_port
        )
        print("✅ Connection successful")
        return conn
    except OperationalError as e:
        print(f"❌ Connection error: {e}")
        return None
  
if __name__ == '__main__':
    conn = create_connection(
        db_name="postgres",
        db_user="postgres",
        db_password="postgres",
        db_host="localhost",
        db_port="5432"
    )
    app.run(debug=True)


def execute_query(connection, query, params=None):
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            connection.commit()
            print("✅ Query executed successfully")
    except Error as e:
        print(f"❌ Error executing query: {e}")
        connection.rollback()


Pixel = Tuple[int, int, int]
Image = List[List[Pixel]]

BLACK_PIXEL: Pixel = (0, 0, 0)
WHITE_PIXEL: Pixel = (255, 255, 255)

HEADER = b'\x89PNG\r\n\x1A\n'


def get_checksum(chunk_type: bytes, data: bytes) -> int:
    checksum = zlib.crc32(chunk_type)
    checksum = zlib.crc32(data, checksum)
    return checksum


def chunk(out: BinaryIO, chunk_type: bytes, data: bytes) -> None:
    out.write(struct.pack('>I', len(data)))
    out.write(chunk_type)
    out.write(data)
    checksum = get_checksum(chunk_type, data)
    out.write(struct.pack('>I', checksum))

def make_ihdr(width: int, height: int, bit_depth: int, color_type: int) -> bytes:
    return struct.pack('>2I5B', width, height, bit_depth, color_type, 0, 0, 0)

def encode_data(img: Image) -> List[int]:
    ret = []
    for row in img:
        ret.append(0)
        color_values = [
            color_value
            for pixel in row
            for color_value in pixel
        ]
        ret.extend(color_values)
    return ret

def compress_data(data: List[int]) -> bytes:
    data_bytes = bytearray(data)
    return zlib.compress(data_bytes)

def make_idat(img: Image) -> bytes:
    encoded_data = encode_data(img)
    compressed_data = compress_data(encoded_data)
    return compressed_data

def dump_png(out: BinaryIO, img: Image) -> None:
    out.write(HEADER)  # start by writing the header
    assert len(img) > 0  # assume we were not given empty image data
    width = len(img[0])
    height = len(img)
    bit_depth = 8  # bits per pixel
    color_type = 2  # pixel is RGB triple
    ihdr_data = make_ihdr(width, height, bit_depth, color_type)
    chunk(out, b'IHDR', ihdr_data)
    compressed_data = make_idat(img)
    chunk(out, b'IDAT', data=compressed_data)
    chunk(out, b'IEND', data=b'')

def save_png(img: Image, filename: str) -> None:
    with open(filename, 'wb') as out:
        dump_png(out, img)

