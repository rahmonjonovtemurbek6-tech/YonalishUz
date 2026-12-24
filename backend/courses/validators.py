import os
from rest_framework import serializers


IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
PDF_EXTENSIONS = {'.pdf'}
VIDEO_EXTENSIONS = {'.mp4', '.webm', '.mov', '.m4v'}
ATTACHMENT_EXTENSIONS = {'.pdf', '.zip', '.rar', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx', '.txt', '.py', '.js', '.html', '.css', '.json', '.png', '.jpg', '.jpeg'}


def validate_uploaded_file(file_obj, allowed_extensions, max_mb, label='Fayl'):
    if not file_obj:
        return file_obj
    ext = os.path.splitext(file_obj.name or '')[1].lower()
    if ext not in allowed_extensions:
        exts = ', '.join(sorted(allowed_extensions))
        raise serializers.ValidationError(f'{label} formati ruxsat etilmagan ({exts}).')
    max_bytes = max_mb * 1024 * 1024
    if getattr(file_obj, 'size', 0) > max_bytes:
        raise serializers.ValidationError(f'{label} hajmi {max_mb} MB dan oshmasligi kerak.')
    return file_obj


def validate_image_file(file_obj):
    return validate_uploaded_file(file_obj, IMAGE_EXTENSIONS, 5, 'Rasm')


def validate_pdf_file(file_obj):
    return validate_uploaded_file(file_obj, PDF_EXTENSIONS, 20, 'PDF fayl')


def validate_video_file(file_obj):
    return validate_uploaded_file(file_obj, VIDEO_EXTENSIONS, 100, 'Video fayl')


def validate_attachment_file(file_obj):
    return validate_uploaded_file(file_obj, ATTACHMENT_EXTENSIONS, 25, 'Qoʻshimcha fayl')
