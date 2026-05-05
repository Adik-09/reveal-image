import logging
from django.contrib import admin
from django.conf import settings
from .models import GameImage
from .tile_processor import process_image

logger = logging.getLogger(__name__)


@admin.register(GameImage)
class GameImageAdmin(admin.ModelAdmin):
    list_display = ('id', 'answer', 'is_active', 'tile_count')
    list_filter = ('is_active',)
    search_fields = ('answer',)
    readonly_fields = ('tile_urls',)

    def tile_count(self, obj):
        return len(obj.tile_urls) if obj.tile_urls else 0
    tile_count.short_description = 'Tiles'

    def save_model(self, request, obj, form, change):
        """On save, process the image into tiles and upload to Cloudinary."""
        # Save first to get an ID and persist the original image
        super().save_model(request, obj, form, change)

        # Only process if image was uploaded/changed or tiles are missing
        if 'original_image' in form.changed_data or not obj.tile_urls:
            if not settings.CLOUDINARY_URL and not getattr(settings, 'CLOUDINARY_CLOUD_NAME', None):
                logger.warning('Cloudinary not configured — skipping tile processing.')
                return

            try:
                obj.tile_urls = process_image(obj.original_image, obj.id)
                obj.save(update_fields=['tile_urls'])
                logger.info(f'Processed {len(obj.tile_urls)} tiles for image #{obj.id}')
            except Exception as e:
                logger.error(f'Tile processing failed for image #{obj.id}: {e}')
