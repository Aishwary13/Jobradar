import os
import json
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import google.auth.transport.requests
import base64
from abc import ABC
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly"
]
class gmailClass(ABC):
    
    @staticmethod
    def get_valid_gmail_service(access_token, refresh_token, client_id, client_secret):
        # Initialize credentials with all necessary OAuth components
        creds = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret
        )

        # Check if the access token is expired or needs refreshing
        if not creds.valid:
            if creds.expired and creds.refresh_token:
                print("Access token expired! Refreshing...")
                # Request a fresh access token using the refresh token
                request = google.auth.transport.requests.Request()
                creds.refresh(request)
                
                # CRITICAL: Save this new access token to your database or session!
                new_access_token = creds.token
                print(f"New Access Token Generated: {new_access_token}")
                # update_your_db(new_access_token) 

        # Build and return the service using valid credentials
        print("Active Scopes:")
        print(creds.scopes)
        
        return build('gmail', 'v1', credentials=creds)
    
    
    # pagination to be added
    @staticmethod
    def list_messages(service, query: str = ""):
        """Lists the user's Gmail messages matching a specific query."""
        try:
            results = service.users().messages().list(userId='me', q=query).execute()
            messages = results.get('messages', [])
            return messages
        except HttpError as error:
            print(f"An error occurred: {error}")
            return []
    
    
    @staticmethod
    def _decode_body_data(data: str) -> str:
        """
        Decode Gmail's URL-safe base64 encoded body data.

        Gmail may omit '=' padding, so we add it before decoding.
        """
        if not data:
            return ""

        try:
            padding = "=" * (-len(data) % 4)
            decoded_bytes = base64.urlsafe_b64decode(data + padding)

            return decoded_bytes.decode("utf-8", errors="replace")

        except (ValueError, UnicodeDecodeError) as error:
            print(f"Failed to decode Gmail body: {error}")
            return ""

    
    @staticmethod
    def extract_email_content(payload: dict) -> dict:
        """
        Parse a Gmail MIME payload and return normalized email content.

        Returns:
            {
                "body_text": str,
                "body_html": str,
                "attachments": [
                    {
                        "filename": str,
                        "mime_type": str,
                        "size": int,
                        "attachment_id": str | None
                    }
                ]
            }

        Notes:
        - text/plain is preferred for LLM extraction.
        - text/html is preserved separately.
        - multipart/alternative is handled without concatenating
            both representations together.
        - Attachment metadata is collected, but attachment contents
            are not downloaded here.
        """

        body_text = ""
        body_html = ""
        attachments = []

        def traverse(part):
            nonlocal body_text, body_html

            mime_type = part.get("mimeType", "")
            filename = part.get("filename", "")
            body = part.get("body", {}) or {}

            body_data = body.get("data")
            attachment_id = body.get("attachmentId")
            size = body.get("size", 0)

            # --------------------------------------------------
            # Attachment
            # --------------------------------------------------
            if filename:
                attachments.append({
                    "filename": filename,
                    "mime_type": mime_type,
                    "size": size,
                    "attachment_id": attachment_id
                })

            # --------------------------------------------------
            # Body content
            # --------------------------------------------------
            if mime_type == "text/plain" and body_data:
                decoded = gmailClass._decode_body_data(body_data)

                # Keep the first usable text/plain representation.
                #
                # We don't blindly concatenate every text/plain
                # part because multipart structures can contain
                # repeated/alternative content.
                if decoded and not body_text:
                    body_text = decoded

            elif mime_type == "text/html" and body_data:
                decoded = gmailClass._decode_body_data(body_data)

                if decoded and not body_html:
                    body_html = decoded

            # --------------------------------------------------
            # Nested MIME parts
            # --------------------------------------------------
            for child in part.get("parts", []) or []:
                traverse(child)

        traverse(payload)

        # If there is no plain-text version, HTML is still useful
        # as a fallback for the extraction step.
        extraction_text = body_text if body_text else body_html

        return {
            "body_text": body_text,
            "body_html": body_html,
            "extraction_text": extraction_text,
            "attachments": attachments
        }

    @staticmethod
    def search_gmail(service, search_query: str) -> list:
        """
        Search Gmail messages and return normalized email objects.

        This method retrieves the message metadata + full MIME payload
        needed by JobRadar's Extraction step.

        Pagination should eventually be handled by list_messages().
        """

        try:
            # list_messages() is responsible for Gmail search/pagination.
            messages = gmailClass.list_messages(
                service,
                query=search_query
            )

            if not messages:
                print(f"No messages found for query: '{search_query}'")
                return []

            print(
                f"Found {len(messages)} messages. "
                f"Fetching full message details..."
            )

            fetched_emails = []

            for msg_info in messages:

                msg = (
                    service.users()
                    .messages()
                    .get(
                        userId="me",
                        id=msg_info["id"],
                        format="full"
                    )
                    .execute()
                )

                payload = msg.get("payload", {})
                headers = payload.get("headers", []) or []

                # --------------------------------------------------
                # Header extraction
                # --------------------------------------------------
                header_map = {}

                for header in headers:
                    name = header.get("name", "").lower()
                    value = header.get("value", "")

                    if name:
                        header_map[name] = value

                subject = header_map.get("subject", "")
                sender = header_map.get("from", "")
                to = header_map.get("to", "")
                cc = header_map.get("cc", "")
                bcc = header_map.get("bcc", "")
                reply_to = header_map.get("reply-to", "")
                date_header = header_map.get("date", "")

                # --------------------------------------------------
                # MIME content
                # --------------------------------------------------
                content = gmailClass.extract_email_content(payload)

                # --------------------------------------------------
                # Gmail timestamp
                # --------------------------------------------------
                internal_date = msg.get("internalDate")

                received_at = None

                if internal_date:
                    try:
                        received_at = datetime.fromtimestamp(
                            int(internal_date) / 1000,
                            tz=timezone.utc
                        ).isoformat()

                    except (ValueError, TypeError):
                        received_at = None

                # Gmail's Date header can also be useful as metadata.
                parsed_date = None

                if date_header:
                    try:
                        parsed_date = parsedate_to_datetime(
                            date_header
                        ).isoformat()

                    except (ValueError, TypeError, IndexError):
                        parsed_date = None

                # --------------------------------------------------
                # Normalized JobRadar email object
                # --------------------------------------------------
                email_data = {
                    # Gmail identifiers
                    "gmail_message_id": msg.get("id"),
                    "thread_id": msg.get("threadId"),
                    "history_id": msg.get("historyId"),

                    # Gmail metadata
                    "label_ids": msg.get("labelIds", []),
                    "size_estimate": msg.get("sizeEstimate"),

                    # Raw email metadata
                    "raw_sender": sender,
                    "raw_subject": subject,
                    "raw_snippet": msg.get("snippet", ""),
                    "raw_to": to,
                    "raw_cc": cc,
                    "raw_bcc": bcc,
                    "raw_reply_to": reply_to,

                    # Dates
                    "received_at": received_at,
                    "email_date": parsed_date,

                    # MIME/body
                    "body_text": content["body_text"],
                    "body_html": content["body_html"],

                    # Best representation to give Extraction
                    "extraction_text": content["extraction_text"],

                    # Attachment metadata
                    "attachments": content["attachments"],
                }

                fetched_emails.append(email_data)

                print(
                    f"\n- From: {sender}"
                    f"\n  Subject: {subject}"
                    f"\n  Received: {received_at}"
                    f"\n  Thread: {msg.get('threadId')}"
                )

            return fetched_emails

        except HttpError as error:
            print(f"Gmail API error: {error}")
            return []

        except Exception as error:
            print(f"Unexpected Gmail extraction error: {error}")
            return []
   


if __name__ == "__main__":
    # Example usage
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    token_path = os.path.join(base_dir, 'auth_tokens', 'test_user_token.json')
    
    if not os.path.exists(token_path):
        print("Token file not found. Please authenticate first.")
    else:
        with open(token_path, 'r') as f:
            token_data = json.load(f)
        
        
        service = gmailClass.get_valid_gmail_service(
            access_token=token_data['token'],
            refresh_token=token_data['refresh_token'],
            client_id=token_data['client_id'],
            client_secret=token_data['client_secret']
        )
        
        query = input("Enter your Gmail query :")
        fetched_emails = gmailClass.search_gmail(service, query)
        
        with open('temp_files/output/fetched_emails.json','w') as f:
            json.dump(fetched_emails,f,indent = 2)
