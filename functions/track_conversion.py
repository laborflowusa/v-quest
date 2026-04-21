import json
import os
from supabase import create_client, Client

url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_ANON_KEY")
supabase: Client = create_client(url, key)

def handler(event, context):
    if event.get("httpMethod") == "POST":
        body = json.loads(event.get("body", "{}"))
        user_id = body.get("user_id")
        link_id = body.get("link_id")
        commission = body.get("commission", 0)
    else:
        params = event.get("queryStringParameters", {})
        user_id = params.get("user_id")
        link_id = params.get("link_id")
        commission = params.get("commission", 0)
    
    if not user_id or not link_id:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "Missing user_id or link_id"})
        }
    
    user_response = supabase.table("user_bandit_states").select("*").eq("user_id", user_id).execute()
    
    if user_response.data:
        arms = user_response.data[0]["arms"]
        for arm in arms:
            if arm["link_id"] == int(link_id):
                arm["alpha"] += 1
                break
        supabase.table("user_bandit_states").update({"arms": arms}).eq("user_id", user_id).execute()
    
    supabase.table("conversions").insert({
        "user_id": user_id,
        "link_id": int(link_id),
        "commission": float(commission)
    }).execute()
    
    return {
        "statusCode": 200,
        "body": json.dumps({"status": "success"})
    }