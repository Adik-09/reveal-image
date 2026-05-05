from django.db import models


class GameImage(models.Model):
    """
    An image used in the game. On save via Django Admin, the original image
    is split into 25 tiles (5x5 grid) and uploaded to Cloudinary.
    The 25 tile URLs are stored in tile_urls as a JSON list.
    """
    original_image = models.ImageField(upload_to='game_images/')
    answer = models.CharField(max_length=100, help_text='The correct answer for this image (case-insensitive).')
    tile_urls = models.JSONField(
        default=list,
        blank=True,
        help_text='Auto-populated: list of 25 Cloudinary tile URLs after processing.',
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Only active images are used in games.',
    )

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'#{self.id} — {self.answer}'
