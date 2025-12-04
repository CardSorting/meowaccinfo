<div align="center">
<img width="1200" height="475" alt="GHBanner" src="https://github.com/user-attachments/assets/0aa67016-6eaf-458a-adb2-6e31a0763ed6" />
</div>

# Nekomimi Magic Editor - Django Web App

A Django web application that transforms images into kawaii educational posters using Google's Gemini AI. Upload any image and watch it transform into a professional, anime-style educational poster with nekomimi (cat-girl) characters.

## Features

- 🎨 Transform images into kawaii educational posters
- 🐱 Automatic nekomimi (cat-girl) character conversion
- ✨ Beautiful, modern UI with Tailwind CSS
- 🚀 Fast image processing with Gemini 2.0 Flash
- 📱 Responsive design for all devices
- 👥 **Social Media Features:**
  - User authentication (signup, login, logout)
  - Share your infographics to a public feed
  - Like and comment on posts
  - Follow other users
  - User profiles with post history
  - Feed with "All Posts" and "Following" views

## Prerequisites

- Python 3.10 or higher
- Google Gemini API key ([Get one here](https://makersuite.google.com/app/apikey))
- Redis server (for background task processing)
  - macOS: `brew install redis && brew services start redis`
  - Linux: `sudo apt-get install redis-server && sudo systemctl start redis`

## Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd nekomimi-magic-editor
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   
   Create a `.env` file in the project root (or set environment variables):
   ```bash
   # Django Settings
   SECRET_KEY=your-secret-key-here
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1
   
   # Gemini API
   GEMINI_API_KEY=your-gemini-api-key-here
   ```
   
   Or export them directly:
   ```bash
   export GEMINI_API_KEY=your-gemini-api-key-here
   export SECRET_KEY=your-secret-key-here
   export DEBUG=True
   export ALLOWED_HOSTS=localhost,127.0.0.1
   ```

5. **Run database migrations:**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Collect static files:**
   ```bash
   python manage.py collectstatic --noinput
   ```

## Running the Application

### Quick Start (Recommended)

Start both Django server and RQ worker together with a single command:

```bash
./start.sh
```

This script will:
- ✅ Check Python environment and dependencies
- ✅ Verify Redis is running
- ✅ Validate environment variables
- ✅ Start both Django server and RQ worker
- ✅ Provide status information and log locations

To stop both services:
```bash
./stop.sh
```

### Manual Start (Alternative)

If you prefer to start services separately:

#### 1. Start the RQ Worker (Required for image processing)

In a **separate terminal**, start the background worker:

```bash
python manage.py rqworker default high_priority image_processing low_priority --worker-class rq.worker.SimpleWorker
```

Or use the provided script:
```bash
./start_worker.sh
```

**Important:** The worker must be running for image generation and background tasks to work. Keep this terminal open.

#### 2. Start the Django Development Server

In your main terminal:

```bash
python manage.py runserver
```

The application will be available at `http://127.0.0.1:8000/`

- **Feed**: `http://127.0.0.1:8000/` - Browse all shared infographics
- **Editor**: `http://127.0.0.1:8000/editor/` - Create new infographics
- **Login**: `http://127.0.0.1:8000/login/` - Sign in to your account
- **Signup**: `http://127.0.0.1:8000/signup/` - Create a new account

## Project Structure

```
nekomimi-magic-editor/
├── manage.py                 # Django management script
├── requirements.txt          # Python dependencies
├── nekomimi_magic/          # Django project settings
│   ├── settings.py          # Django configuration
│   ├── urls.py              # Main URL routing
│   └── wsgi.py              # WSGI configuration
├── editor/                   # Main Django app
│   ├── models.py            # Database models (Post, Like, Comment, UserProfile, Follow)
│   ├── views.py             # View handlers
│   ├── urls.py              # App URL routing
│   ├── admin.py             # Django admin configuration
│   ├── signals.py           # Django signals for auto-creating profiles
│   ├── services/            # Business logic
│   │   └── gemini_service.py  # Gemini API integration
│   ├── templates/           # HTML templates
│   │   └── editor/
│   │       ├── index.html   # Editor page template
│   │       ├── feed.html    # Feed page template
│   │       ├── post_detail.html  # Post detail page
│   │       ├── profile.html # User profile page
│   │       ├── login.html   # Login page
│   │       └── signup.html  # Signup page
│   └── static/              # Static files (CSS, JS)
│       └── editor/
│           └── js/
│               └── main.js   # Frontend JavaScript
└── media/                    # User-uploaded files (created automatically)
```

## API Endpoints

### Public Endpoints
- `GET /` or `GET /feed/` - Feed page showing all posts
- `GET /editor/` - Image editor page
- `GET /login/` - Login page
- `GET /signup/` - Signup page
- `GET /post/<id>/` - Post detail page
- `GET /user/<username>/` - User profile page

### Authenticated API Endpoints
- `POST /api/generate/` - Generate transformed image
  - Request: `multipart/form-data` with `image` file
  - Response: JSON with `imageUrl` (base64 data URL) and `mimeType`
- `POST /api/post/create/` - Create a new post from generated image
  - Request: `imageUrl`, `title` (optional), `description` (optional)
  - Response: JSON with `post_id` and `post_url`
- `POST /api/post/<id>/like/` - Toggle like on a post
  - Response: JSON with `is_liked` and `like_count`
- `POST /api/post/<id>/comment/` - Add a comment to a post
  - Request: `text` (comment text)
  - Response: JSON with comment data
- `POST /api/user/<username>/follow/` - Toggle follow relationship
  - Response: JSON with `is_following` and `follower_count`

## Configuration

### Environment Variables

- `GEMINI_API_KEY` (required): Your Google Gemini API key
- `SECRET_KEY` (required): Django secret key for security
- `DEBUG` (optional): Set to `True` for development, `False` for production
- `ALLOWED_HOSTS` (optional): Comma-separated list of allowed hostnames

### Django Settings

Key settings in `nekomimi_magic/settings.py`:
- File upload size limit: 10MB
- Static files served from `/static/`
- Media files served from `/media/` (in development)

## Development

### Running Tests

```bash
python manage.py test
```

### Creating a Superuser

```bash
python manage.py createsuperuser
```

### Accessing Django Admin

Visit `http://127.0.0.1:8000/admin/` after creating a superuser.

## Production Deployment

For production deployment:

1. Set `DEBUG=False` in your environment
2. Set a secure `SECRET_KEY`
3. Configure `ALLOWED_HOSTS` with your domain
4. Set up a proper web server (e.g., Gunicorn + Nginx)
5. Configure static file serving
6. Set up proper database (PostgreSQL recommended)
7. Use environment variables or a secrets manager for API keys

## Troubleshooting

### "GEMINI_API_KEY is not set"
- Make sure you've set the `GEMINI_API_KEY` environment variable
- Check that your `.env` file is in the project root (if using one)

### Image generation fails
- Verify your Gemini API key is valid
- Check that you have API quota available
- Ensure the uploaded image is a valid image file
- **Make sure the RQ worker is running** (see "Running the Application" section)
- Check worker terminal for error messages

### Tasks not processing / stuck in "pending"
- Ensure the RQ worker is running: `python manage.py rqworker default --worker-class rq.worker.SimpleWorker`
- Verify Redis is running: `redis-cli ping` (should return `PONG`)
- Check worker terminal for errors
- Visit `/django-rq/` to monitor queue status

### Static files not loading
- Run `python manage.py collectstatic`
- Check that `STATIC_URL` and `STATIC_ROOT` are configured correctly

## License

This project is open source and available under the MIT License.

## Support

For issues or questions, please open an issue on the project repository.
