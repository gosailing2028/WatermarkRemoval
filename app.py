import os
import io
import uuid
import cv2
import numpy as np
from flask import Flask, request, jsonify, send_file, render_template, abort
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, 'uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_EXT = {'jpg', 'jpeg', 'png', 'bmp', 'webp'}

STORE = {}


def allowed(fn):
    return '.' in fn and fn.rsplit('.', 1)[1].lower() in ALLOWED_EXT


def img_to_bytes(img, fmt='.png'):
    ok, buf = cv2.imencode(fmt, img)
    if not ok:
        return None
    return buf.tobytes()


def bytes_to_img(data):
    arr = np.frombuffer(data, np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({'error': 'Missing "file" field'}), 400
    f = request.files['file']
    if not f or f.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    if not allowed(f.filename):
        return jsonify({'error': 'Unsupported image format'}), 400
    data = f.read()
    img = bytes_to_img(data)
    if img is None:
        return jsonify({'error': 'Could not decode image'}), 400
    fid = uuid.uuid4().hex
    ext = '.' + secure_filename(f.filename).rsplit('.', 1)[1].lower()
    src_path = os.path.join(UPLOAD_DIR, f'{fid}_src{ext}')
    with open(src_path, 'wb') as fp:
        fp.write(data)
    h, w = img.shape[:2]
    STORE[fid] = {'src': src_path, 'ext': ext, 'w': w, 'h': h, 'src_bytes': data}
    return jsonify({
        'fid': fid,
        'width': w,
        'height': h,
        'ext': ext
    })


@app.route('/img/<fid>/<kind>')
def serve_img(fid, kind):
    info = STORE.get(fid)
    if not info:
        abort(404)
    if kind == 'src':
        return send_file(io.BytesIO(info['src_bytes']), mimetype='image/png')
    elif kind == 'mask':
        mask_bytes = info.get('mask_bytes')
        if not mask_bytes:
            abort(404)
        return send_file(io.BytesIO(mask_bytes), mimetype='image/png')
    elif kind == 'result':
        result_bytes = info.get('result_bytes')
        if not result_bytes:
            abort(404)
        ext = info['ext']
        mime = 'image/jpeg' if ext in ('.jpg', '.jpeg') else 'image/png'
        return send_file(io.BytesIO(result_bytes), mimetype=mime)
    abort(404)


def build_mask_from_drawings(drawings, w, h):
    mask = np.zeros((h, w), dtype=np.uint8)
    if not drawings:
        return mask
    for d in drawings:
        t = d.get('type')
        if t == 'rect':
            x1 = max(0, int(d.get('x1', 0)))
            y1 = max(0, int(d.get('y1', 0)))
            x2 = min(w, int(d.get('x2', w)))
            y2 = min(h, int(d.get('y2', h)))
            if x2 > x1 and y2 > y1:
                cv2.rectangle(mask, (x1, y1), (x2, y2), 255, -1)
        elif t == 'stroke':
            pts = d.get('points', [])
            size = int(d.get('size', 15))
            if len(pts) < 1:
                continue
            last = None
            for p in pts:
                x = int(p.get('x', 0))
                y = int(p.get('y', 0))
                cv2.circle(mask, (x, y), size, 255, -1)
                if last is not None:
                    cv2.line(mask, last, (x, y), 255, size * 2)
                last = (x, y)
        elif t == 'erase':
            pts = d.get('points', [])
            size = int(d.get('size', 15))
            if len(pts) < 1:
                continue
            last = None
            for p in pts:
                x = int(p.get('x', 0))
                y = int(p.get('y', 0))
                cv2.circle(mask, (x, y), size, 0, -1)
                if last is not None:
                    cv2.line(mask, last, (x, y), 0, size * 2)
                last = (x, y)
    return mask


@app.route('/api/mask', methods=['POST'])
def set_mask():
    payload = request.get_json(silent=True) or {}
    fid = payload.get('fid')
    info = STORE.get(fid)
    if not info:
        return jsonify({'error': 'Session not found'}), 404
    drawings = payload.get('drawings', [])
    mask = build_mask_from_drawings(drawings, info['w'], info['h'])
    mask_color = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
    info['mask_bytes'] = img_to_bytes(mask_color, '.png')
    info['mask_array'] = mask
    return jsonify({
        'ok': True,
        'pixels': int(np.count_nonzero(mask)),
        'mask_url': f'/img/{fid}/mask'
    })


@app.route('/api/auto_mask', methods=['POST'])
def auto_mask():
    payload = request.get_json(silent=True) or {}
    fid = payload.get('fid')
    threshold = int(payload.get('threshold', 230))
    info = STORE.get(fid)
    if not info:
        return jsonify({'error': 'Session not found'}), 404
    img = bytes_to_img(info['src_bytes'])
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    mask = cv2.dilate(mask, kernel, iterations=1)
    mask_color = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
    info['mask_bytes'] = img_to_bytes(mask_color, '.png')
    info['mask_array'] = mask
    return jsonify({
        'ok': True,
        'pixels': int(np.count_nonzero(mask)),
        'mask_url': f'/img/{fid}/mask'
    })


@app.route('/api/remove', methods=['POST'])
def remove():
    payload = request.get_json(silent=True) or {}
    fid = payload.get('fid')
    method = payload.get('method', 'telea')
    radius = int(payload.get('radius', 5))
    info = STORE.get(fid)
    if not info:
        return jsonify({'error': 'Session not found'}), 404
    img = bytes_to_img(info['src_bytes'])
    mask = info.get('mask_array')
    if mask is None:
        drawings = payload.get('drawings', [])
        mask = build_mask_from_drawings(drawings, info['w'], info['h'])
    if np.count_nonzero(mask) == 0:
        return jsonify({'error': 'Please mark at least one watermark area first'}), 400
    flag = cv2.INPAINT_TELEA if method == 'telea' else cv2.INPAINT_NS
    result = cv2.inpaint(img, mask, radius, flag)
    ext = info['ext']
    if ext in ('.jpg', '.jpeg'):
        rbytes = img_to_bytes(result, '.jpg')
        mime = 'image/jpeg'
        dlname = 'removed.jpg'
    else:
        rbytes = img_to_bytes(result, '.png')
        mime = 'image/png'
        dlname = 'removed.png'
    info['result_bytes'] = rbytes
    info['result_mime'] = mime
    info['result_name'] = dlname
    return jsonify({
        'ok': True,
        'result_url': f'/img/{fid}/result',
        'download_url': f'/download/{fid}'
    })


@app.route('/download/<fid>')
def download(fid):
    info = STORE.get(fid)
    if not info or not info.get('result_bytes'):
        abort(404)
    return send_file(
        io.BytesIO(info['result_bytes']),
        mimetype=info.get('result_mime', 'image/png'),
        as_attachment=True,
        download_name=info.get('result_name', 'removed.png')
    )


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
