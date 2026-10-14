import os
from ibm_watsonx_orchestrate.agent_builder.channels import SlackChannel, SlackTeam
from dotenv import load_dotenv

load_dotenv()
# Define the channel configuration
channel = SlackChannel(
    name="production_slack_channel",
    description="Main customer support Slack channel for production environment",
    client_id=os.getenv("SLACK_CLIENT_ID"),
    client_secret=os.getenv("SLACK_CLIENT_SECRET"),
    signing_secret=os.getenv("SLACK_SIGNING_SECRET"),
    teams=[
        SlackTeam(
            id=os.getenv("SLACK_TEAM_ID"),  # Slack team/workspace ID
            bot_access_token=os.getenv("SLACK_BOT_TOKEN")  # Bot User OAuth Token (xoxb-...)
        )
    ],
    sso_enabled=os.getenv("SLACK_SSO_ENABLED"),
    sso_url=os.getenv("SLACK_SSO_URL"),
    sso_user_prompt_text=os.getenv("SLACK_SSO_USER_PROMPT_TEXT"),
    sso_user_prompt_label=os.getenv("SLACK_SSO_USER_PROMPT_LABEL"),
    sso_cert=os.getenv("SLACK_SSO_CERT"),
    enable_feedback=False,         # Optional: show thumbs up/down on every agent response
    respond_in_thread=False,       # Optional: always reply in thread (Slack channels only, no effect in DMs)
    use_v2_chat_completions=False, # Optional: use Go runtime v2 chat completions
)
