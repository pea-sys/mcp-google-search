from mcp.server.fastmcp import FastMCP, Context
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import os
from dotenv import load_dotenv
load_dotenv()
API_KEY = os.getenv("GOOGLE_CSE_API_KEY")
CX_ID = os.getenv("GOOGLE_CX_ID")

# MCPサーバーの初期化
mcp = FastMCP()

@mcp.tool()
async def google_search(query: str, ctx: Context) -> str:
    """
    Google Custom Search APIを使用してウェブ検索を行うツール

    Args:
        query (str): 検索クエリ
        ctx (Context): MCPのコンテキストオブジェクト
    """

    if not query or not query.strip():
      raise ValueError("検索クエリが空です。")

    if len(query) > 100:
      raise ValueError("検索クエリが長すぎます。100文字以内にしてください。")

    if not API_KEY or not CX_ID:
      raise ValueError("Google CSE APIキーまたはCX IDが設定されていません。")

    await ctx.info(f"Google検索を実行中: {query}")

    try:
      service = build("customsearch", "v1", developerKey=API_KEY)
      res = service.cse().list(q=query, cx=CX_ID,num=5, gl="jp",lr="lang_ja").execute()
    except HttpError as e:
      if e.res.status == 403:
        await ctx.error(f"Google検索APIエラー: {e.res.status} - {e._get_reason()}")
        raise Exception("Google検索APIの利用制限に達した可能性があります。１日１００回までの制限を超えた可能性があります。")
      else:
        await ctx.error(f"Google検索APIエラー: {str(e)}")
        raise Exception("Google検索エラーが発生しました。しばらくしてから再試行してください。")
    except Exception as e:
      await ctx.error(f"Google検索中にエラーが発生しました: {str(e)}")
      raise Exception("検索中にエラーが発生しました。インターネット接続を確認してください。")  


    items = res.get("items", [])
    if not items:
      return "検索結果が見つかりませんでした。"
        
    cleaned = []
    for rank, it in enumerate(items, start=1):
      meta = it.get("pagemap", {}).get("metatags", [{}])[0]
      published = meta.get("article:published_time") or meta.get("og:updated_time")

      cleaned.append({
          "rank": rank,
          "title": it.get("title"),
          "snippet": it.get("snippet"),
          "url": it.get("link"),
          "domain": it.get("displayLink"),
          "published_at": published
      })

    await ctx.info(f"検索完了：{len(cleaned)}件の結果を取得しました。")
    return str(cleaned)
    

if __name__ == "__main__":
  mcp.run(transport="stdio")