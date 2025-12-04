"""
Django management command to set up Supabase Storage bucket.

Usage:
    python manage.py setup_supabase_storage
    python manage.py setup_supabase_storage --bucket-name custom-bucket
    python manage.py setup_supabase_storage --public
"""
from django.core.management.base import BaseCommand
from django.conf import settings
from editor.utils.storage_utils import create_storage_bucket, list_buckets, get_supabase_client


class Command(BaseCommand):
    help = 'Set up Supabase Storage bucket for media files'

    def add_arguments(self, parser):
        parser.add_argument(
            '--bucket-name',
            type=str,
            default=None,
            help='Name of the bucket to create (defaults to SUPABASE_STORAGE_BUCKET setting)',
        )
        parser.add_argument(
            '--public',
            action='store_true',
            help='Make the bucket publicly accessible (default: True)',
        )
        parser.add_argument(
            '--list',
            action='store_true',
            help='List all existing buckets',
        )

    def handle(self, *args, **options):
        # Check if Supabase is configured
        if not getattr(settings, 'SUPABASE_URL', None) or not getattr(settings, 'SUPABASE_KEY', None):
            self.stdout.write(
                self.style.ERROR(
                    'Supabase is not configured. Please set SUPABASE_URL and SUPABASE_KEY '
                    'in your environment variables or settings.'
                )
            )
            return

        # List buckets if requested
        if options['list']:
            self.stdout.write(self.style.SUCCESS('Listing Supabase Storage buckets...'))
            buckets = list_buckets()
            if buckets:
                for bucket in buckets:
                    self.stdout.write(
                        f"  - {bucket['name']} (ID: {bucket['id']}, "
                        f"Public: {bucket['public']})"
                    )
            else:
                self.stdout.write(self.style.WARNING('No buckets found.'))
            return

        # Get bucket name
        bucket_name = options['bucket_name'] or getattr(settings, 'SUPABASE_STORAGE_BUCKET', 'media')
        public = options.get('public', True)

        self.stdout.write(
            self.style.SUCCESS(f'Setting up Supabase Storage bucket: {bucket_name}')
        )

        # Create bucket
        if create_storage_bucket(bucket_name, public=public):
            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully set up bucket "{bucket_name}" '
                    f'({"public" if public else "private"})'
                )
            )
            self.stdout.write(
                self.style.SUCCESS(
                    '\nNext steps:'
                    '\n1. Set USE_SUPABASE_STORAGE=True in your environment'
                    '\n2. Set SUPABASE_STORAGE_BUCKET=' + bucket_name + ' in your environment'
                    '\n3. Restart your Django application'
                )
            )
        else:
            self.stdout.write(
                self.style.ERROR(f'Failed to set up bucket "{bucket_name}"')
            )

