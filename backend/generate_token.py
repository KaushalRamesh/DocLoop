import os
import sys

# Add the parent directory to sys.path so we can import from app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app.calling.email_service import get_gmail_service

def main():
    print("Initializing Gmail API...")
    print("If this is your first time, a browser window will open.")
    print("Please log in with your Gmail account and grant the requested permissions.")
    
    # This will trigger the OAuth flow and create token.json
    service = get_gmail_service()
    
    if service:
        print("\n✅ Success! Gmail API is authorized.")
        print("token.json has been created in the backend directory.")
        print("You can now send emails through the symptom checker.")
    else:
        print("\n❌ Failed to authorize Gmail API.")

if __name__ == "__main__":
    main()
