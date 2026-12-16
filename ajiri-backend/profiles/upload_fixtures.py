"""Synthetic document builders used only by tests."""
import io
import struct
from docx import Document


def pdf_bytes(size=None):
    data = b'%PDF-1.4\nSynthetic test CV\n%%EOF\n'
    if size:
        data = data[:-6] + b' ' * (size - len(data)) + data[-6:]
    return data


def text_pdf_bytes(lines):
    """A small but real PDF whose text layer holds `lines` (one per text line)."""
    def escape(value):
        return value.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
    ops = ['BT', '/F1 10 Tf', '13 TL', '40 800 Td']
    for line in lines:
        ops.append(f'({escape(line)}) Tj T*')
    ops.append('ET')
    stream = '\n'.join(ops).encode('latin-1')
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> '
        b'/Contents 5 0 R >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
        b'<< /Length ' + str(len(stream)).encode() + b' >>\nstream\n' + stream + b'\nendstream',
    ]
    output = bytearray(b'%PDF-1.4\n')
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output += f'{number} 0 obj\n'.encode() + body + b'\nendobj\n'
    xref = len(output)
    output += f'xref\n0 {len(objects) + 1}\n0000000000 65535 f \n'.encode()
    for offset in offsets:
        output += f'{offset:010d} 00000 n \n'.encode()
    output += f'trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode()
    return bytes(output)


def text_docx_bytes(paragraphs, table_rows=()):
    output = io.BytesIO()
    document = Document()
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)
    if table_rows:
        table = document.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for row, values in zip(table.rows, table_rows):
            for cell, value in zip(row.cells, values):
                cell.text = value
    document.save(output)
    return output.getvalue()


def docx_bytes():
    output = io.BytesIO()
    document = Document()
    document.add_paragraph('Synthetic test CV')
    document.save(output)
    return output.getvalue()


def doc_bytes():
    header = bytearray(512)
    header[:8] = bytes.fromhex('d0cf11e0a1b11ae1')
    struct.pack_into('<HHHH', header, 26, 3, 0xfffe, 9, 6)
    struct.pack_into('<I', header, 44, 1)
    struct.pack_into('<I', header, 48, 1)
    struct.pack_into('<109I', header, 76, 0, *([0xffffffff] * 108))
    fat = struct.pack('<128I', 0xfffffffd, 0xfffffffe, 0xfffffffe, *([0xffffffff] * 125))
    directory = bytearray(512)
    name = 'WordDocument'.encode('utf-16le') + b'\0\0'
    directory[:len(name)] = name
    struct.pack_into('<H', directory, 64, len(name))
    directory[66] = 2
    return bytes(header) + fat + bytes(directory) + b'\0' * 512
