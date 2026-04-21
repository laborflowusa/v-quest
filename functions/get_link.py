import json
import random
import os
from supabase import create_client, Client

url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_ANON_KEY")
supabase: Client = create_client(url, key)

def handler(event, context):
    user_id = event.get("queryStringParameters", {}).get("user_id")
    
    if not user_id:
        cookies = event.get("headers", {}).get("cookie", "")
        if "user_id=" in cookies:
            user_id = cookies.split("user_id=")[1].split(";")[0]
        else:
            user_id = "anonymous_" + str(random.randint(1, 1000000))
    
    links_response = supabase.table("links").select("*").execute()
    links = links_response.data
    
    if not links:
        return {
            "statusCode": 200,
            "body": json.dumps({"affiliate_link": "https://example.com/no-links"})
        }
    
    user_response = supabase.table("user_bandit_states").select("*").eq("user_id", user_id).execute()
    
    if user_response.data:
        arms = user_response.data[0]["arms"]
    else:
        arms = []
        for link in links:
            arms.append({
                "link_id": link["id"],
                "alpha": 1,
                "beta": 1,
                "commission": float(link["commission"])
            })
        supabase.table("user_bandit_states").insert({
            "user_id": user_id,
            "arms": arms
        }).execute()
    
    best_link = None
    best_score = -1
    
    for arm in arms:
        sample = random.betavariate(arm["alpha"], arm["beta"])
        score = sample * arm["commission"]
        
        if score > best_score:
            best_score = score
            best_link = next((l for l in links if l["id"] == arm["link_id"]), None)
    
    supabase.table("impressions").insert({
        "user_id": user_id,
        "link_id": best_link["id"]
    }).execute()
    
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Set-Cookie": f"user_id={user_id}; Path=/; Max-Age=31536000"
        },
        "body": json.dumps({
            "affiliate_link": best_link["url"],
            "link_id": best_link["id"]
        })
    }