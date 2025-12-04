# Supabase Migration Guide

This guide will help you migrate your Nekomimi Magic Editor application from SQLite to Supabase PostgreSQL.

## Prerequisites

1. A Supabase account (sign up at https://app.supabase.com)
2. A Supabase project created
3. Python 3.8+ installed
4. Your existing Django application running with SQLite

## Step 1: Create a Supabase Project

1. Go to https://app.supabase.com
2. Click "New Project"
3. Fill in your project details:
   - **Name**: Your project name
   - **Database Password**: Choose a strong password (save this!)
   - **Region**: Choose the closest region to your users
4. Wait for the project to be created (takes 1-2 minutes)

## Step 2: Get Your Database Credentials

1. In your Supabase project dashboard, go to **Settings** > **Database**
2. Find the **Connection string** section
3. You'll need these values:
   - **Host**: `db.your-project-ref.supabase.co`
   - **Database name**: Usually `postgres`
   - **User**: Usually `postgres`
   - **Password**: The password you set when creating the project
   - **Port**: `5432`

Alternatively, you can use the connection string format:
```
postgresql://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:5432/postgres
```

## Step 3: Install Dependencies

Install the PostgreSQL adapter for Django:

```bash
pip install psycopg2-binary
```

Or if you're using the requirements file:

```bash
pip install -r requirements.txt
```

## Step 4: Update Environment Variables

1. Open your `.env` file (or create one from `ENV_EXAMPLE.md`)
2. Add your Supabase database credentials:

```env
# Supabase Database Configuration
SUPABASE_DB_NAME=postgres
SUPABASE_DB_USER=postgres
SUPABASE_DB_PASSWORD=your-actual-password-here
SUPABASE_DB_HOST=db.your-project-ref.supabase.co
SUPABASE_DB_PORT=5432
```

Replace:
- `your-actual-password-here` with your Supabase database password
- `your-project-ref` with your actual project reference ID

## Step 5: Test Database Connection

Test that Django can connect to Supabase:

```bash
python manage.py check --database default
```

If successful, you should see no errors.

## Step 6: Run Migrations

Since you're migrating from SQLite to PostgreSQL, you'll need to:

1. **Create fresh migrations** (if you haven't already):
   ```bash
   python manage.py makemigrations
   ```

2. **Apply migrations to Supabase**:
   ```bash
   python manage.py migrate
   ```

This will create all your tables in the Supabase PostgreSQL database.

## Step 7: Migrate Data (Optional)

If you have existing data in your SQLite database that you want to migrate:

### Option A: Using Django's dumpdata/loaddata

1. **Export data from SQLite**:
   ```bash
   # Temporarily switch back to SQLite in settings.py
   python manage.py dumpdata --exclude auth.permission --exclude contenttypes > data.json
   ```

2. **Switch to Supabase** (update settings.py back to Supabase)

3. **Load data into Supabase**:
   ```bash
   python manage.py loaddata data.json
   ```

### Option B: Using pgloader (Advanced)

For larger databases, you might want to use `pgloader`:

```bash
# Install pgloader (macOS)
brew install pgloader

# Convert SQLite to PostgreSQL
pgloader db.sqlite3 postgresql://postgres:password@db.project.supabase.co:5432/postgres
```

**Note**: pgloader requires some adjustments for Django's specific schema. Option A is recommended.

## Step 8: Create Superuser

Create a Django superuser for the admin panel:

```bash
python manage.py createsuperuser
```

## Step 9: Verify Everything Works

1. **Start the development server**:
   ```bash
   python manage.py runserver
   ```

2. **Test the application**:
   - Visit http://localhost:8000
   - Try logging in
   - Create a post
   - Check the admin panel at http://localhost:8000/admin

3. **Check Supabase Dashboard**:
   - Go to your Supabase project
   - Navigate to **Table Editor**
   - You should see all your Django tables

## Step 10: Update Production Settings

If deploying to production:

1. **Set DEBUG=False**:
   ```env
   DEBUG=False
   ```

2. **Update ALLOWED_HOSTS**:
   ```env
   ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
   ```

3. **Use connection pooling** (recommended for production):
   - In Supabase Dashboard, go to **Settings** > **Database**
   - Use the **Connection Pooling** connection string
   - Update `SUPABASE_DB_HOST` to use the pooler host (usually `db.your-project-ref.supabase.co` with port `6543`)

## Troubleshooting

### Connection Errors

**Error: "could not connect to server"**
- Check that your `SUPABASE_DB_HOST` is correct
- Verify your Supabase project is active (not paused)
- Check firewall settings

**Error: "password authentication failed"**
- Verify your `SUPABASE_DB_PASSWORD` is correct
- Check for extra spaces or special characters in your `.env` file

**Error: "SSL connection required"**
- Supabase requires SSL connections
- The settings.py already includes `'sslmode': 'require'` in OPTIONS
- If you still get SSL errors, try `'sslmode': 'prefer'`

### Migration Issues

**Error: "relation already exists"**
- This means tables already exist in Supabase
- You can either:
  - Drop existing tables (if empty): `python manage.py migrate --run-syncdb`
  - Or use `--fake` flag: `python manage.py migrate --fake`

**Error: "column does not exist"**
- Your Supabase database might have an older schema
- Try: `python manage.py migrate --run-syncdb`

### Performance Tips

1. **Use Connection Pooling**: For production, use Supabase's connection pooler (port 6543)
2. **Enable Query Performance Monitoring**: Use Supabase's built-in query monitoring
3. **Add Database Indexes**: Review your models and add indexes for frequently queried fields
4. **Use Supabase Storage**: Consider migrating file uploads to Supabase Storage (see below)

## Optional: Migrate File Storage to Supabase Storage

Currently, the app stores images locally. You can optionally migrate to Supabase Storage:

1. Install Supabase Python client:
   ```bash
   pip install supabase
   ```

2. Update your models to use Supabase Storage URLs
3. Create a custom storage backend (see Django documentation on custom storage)

This is optional and can be done later. The current setup works fine with Supabase database and local file storage.

## Next Steps

- ✅ Database migrated to Supabase
- ✅ All tables created
- ✅ Data migrated (if applicable)
- ⏭️ Consider migrating file storage to Supabase Storage
- ⏭️ Set up database backups in Supabase
- ⏭️ Configure Row Level Security (RLS) policies if needed

## Additional Resources

- [Supabase Documentation](https://supabase.com/docs)
- [Django PostgreSQL Setup](https://docs.djangoproject.com/en/stable/ref/databases/#postgresql-notes)
- [Supabase Connection Pooling](https://supabase.com/docs/guides/database/connecting-to-postgres#connection-pooler)

## Support

If you encounter issues:
1. Check the Supabase project logs in the dashboard
2. Review Django error logs
3. Verify all environment variables are set correctly
4. Check Supabase project status (not paused)

