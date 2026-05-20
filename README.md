# Home Network Monitoring System

A Flask-based web application designed to help parents monitor and manage devices connected to a home network. The system provides device monitoring, bandwidth tracking, activity alerts, device blocking/unblocking, and network activity logging through a simple, user-friendly dashboard.

## Features

- 🔐 **Secure Authentication** - Login with bcrypt-hashed passwords and CSRF protection
- 📱 **Device Management** - Add, block, unblock, and remove devices
- 📊 **Real-time Monitoring** - Track bandwidth usage and device activity levels
- 🚨 **Activity Alerts** - Get notified of unusual network activity
- 📝 **Activity Logging** - Complete audit trail of all network events
- 📥 **Export Logs** - Download activity logs as CSV files
- 🌙 **Dark Mode** - Easy on the eyes for nighttime monitoring
- 📱 **Responsive Design** - Works on desktop and mobile devices

## Screenshots

![Login Page](screenshots/login.png)
![Dashboard](screenshots/dashboard.png)

## Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package manager)

### Step-by-Step Installation

1. **Clone or download the project**
   ```bash
   cd home_network_monitor
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Access the application**
   Open your web browser and navigate to:
   ```
   http://127.0.0.1:5000
   ```

## Default Login Credentials

- **Username:** `parent`
- **Password:** `0000`

⚠️ **Important:** Change the default password after first login!

## Project Structure

```
home_network_monitor/
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
├── README.md              # This file
├── .gitignore             # Git ignore rules
├── .env                   # Environment variables (create this)
│
├── backend/
│   ├── __init__.py
│   └── database.py        # Database utilities (for future use)
│
├── templates/
│   ├── base.html          # Base template
│   ├── login.html         # Login page
│   ├── dashboard.html     # Main dashboard
│   ├── forgot_password.html
│   ├── security_question.html
│   └── reset_password.html
│
├── static/
│   ├── css/
│   │   └── style.css      # Main stylesheet
│   ├── js/
│   │   └── main.js        # Main JavaScript
│   └── img/               # Images (create as needed)
│
└── instance/
    └── network_logs.db    # SQLite database (auto-created)
```

## Configuration

### Environment Variables

Create a `.env` file in the project root for sensitive configuration:

```env
SECRET_KEY=your-secret-key-here
FLASK_ENV=development
FLASK_DEBUG=1
```

### Security Features

- **CSRF Protection:** All forms include CSRF tokens
- **Password Hashing:** Passwords are hashed using bcrypt
- **Session Management:** Secure session handling with configurable timeout
- **Secret Key:** Auto-generated if not provided via environment variable

## Usage Guide

### Adding a Device

1. Log in to the dashboard
2. Enter the device name in the "Add New Device" field
3. Click "Add Device"
4. The device will appear in the Connected Devices list

### Blocking/Unblocking Devices

- Click the **Block** button to prevent a device from accessing the network
- Click the **Unblock** button to restore network access
- Click the **Remove** button to permanently delete a device

### Viewing Activity Logs

The dashboard displays the 5 most recent activity entries. To export all logs:

1. Click the **Export Logs** button
2. A CSV file will be downloaded with complete activity history

### Password Recovery

If you forget your password:

1. Click "Forgot Password?" on the login page
2. Enter your username
3. Answer the security question
4. Set a new password

## Development

### Running in Development Mode

```bash
# Set environment variable
set FLASK_ENV=development  # Windows
export FLASK_ENV=development  # macOS/Linux

# Run with auto-reload
python app.py
```

### Adding New Features

The codebase is structured for easy extension:

1. **New Routes:** Add route functions to `app.py`
2. **New Templates:** Create HTML files in `templates/`
3. **New Styles:** Add CSS to `static/css/style.css`
4. **New Scripts:** Add JavaScript to `static/js/main.js`

## Security Considerations

- Change default credentials immediately
- Use a strong, unique secret key in production
- Enable HTTPS in production
- Regularly update dependencies
- Monitor activity logs for suspicious behavior

## Troubleshooting

### Application won't start

- Ensure Python 3.7+ is installed
- Check that all dependencies are installed: `pip install -r requirements.txt`
- Verify port 5000 is not in use

### Database errors

- Delete `network_logs.db` to reset the database
- Ensure the application has write permissions

### Login issues

- Clear browser cookies and cache
- Verify you're using the correct credentials
- Check that the secret key hasn't changed

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For issues, questions, or suggestions:

- Check the troubleshooting section
- Review the code comments
- Open an issue on GitHub

## Credits

Developed by Ethy

## Version History

- **v1.0.0** - Initial release with core monitoring features
- **v1.1.0** - Added CSRF protection, improved UI/UX, dark mode

---

© 2026 Home Network Monitoring System