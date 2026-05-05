"""
Tile processor: splits an image into a 5x5 grid of 25 tiles
and uploads each to Cloudinary, preserving quality.
"""
import io
import logging

from PIL import Image
import cloudinary.uploader

logger = logging.getLogger(__name__)

GRID_SIZE = 5
TOTAL_TILES = GRID_SIZE * GRID_SIZE
CANVAS_SIZE = 500  # resize original to 500x500
TILE_SIZE = CANVAS_SIZE // GRID_SIZE  # 100x100


def process_image(image_file, image_id: int) -> list[str]:
    """
    Takes an image file, resizes to 500x500 using high-quality LANCZOS,
    splits into 25 tiles (100x100), uploads each to Cloudinary.

    Returns a list of 25 Cloudinary URLs ordered left-to-right, top-to-bottom.
    """
    img = Image.open(image_file)

    # Convert to RGB if necessary (handles PNG with alpha, etc.)
    if img.mode != 'RGB':
        img = img.convert('RGB')

    # High-quality resize using LANCZOS (best downscaling filter)
    img = img.resize((CANVAS_SIZE, CANVAS_SIZE), Image.LANCZOS)

    tile_urls = []

    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            index = row * GRID_SIZE + col

            # Crop tile
            left = col * TILE_SIZE
            upper = row * TILE_SIZE
            right = left + TILE_SIZE
            lower = upper + TILE_SIZE
            tile = img.crop((left, upper, right, lower))

            # Save to buffer with high quality
            buffer = io.BytesIO()
            tile.save(buffer, format='JPEG', quality=95, subsampling=0)
            buffer.seek(0)

            # Upload to Cloudinary
            try:
                result = cloudinary.uploader.upload(
                    buffer,
                    folder=f'reveal_battle/tiles/{image_id}',
                    public_id=f'tile_{index:02d}',
                    resource_type='image',
                    overwrite=True,
                    format='jpg',
                )
                tile_urls.append(result['secure_url'])
                logger.info(f'Uploaded tile {index} for image {image_id}')
            except Exception as e:
                logger.error(f'Failed to upload tile {index} for image {image_id}: {e}')
                raise

    return tile_urls
