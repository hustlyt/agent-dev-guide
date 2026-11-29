"""09 和 10 共用的只读订单表查询。"""

def analyze_table(df, operation: str, column: str | None = None) -> dict:
    """执行允许的表格查询，返回 JSON 友好的记录或明确错误。"""
    if operation == "groupby_sum":
        required = {"region", "net_sales"}
        if not required.issubset(df.columns):
            return {"ok": False, "error": "缺少必需字段", "available_columns": df.columns.tolist()}
        result = (df.groupby("region", as_index=False)["net_sales"].sum()
                    .sort_values(["net_sales", "region"], ascending=[False, True]))
        return {"ok": True, "rows": result.to_dict("records")}
    if operation == "filter_sort_topk":
        required = {"channel", "units", "net_sales", "order_id"}
        if not required.issubset(df.columns):
            return {"ok": False, "error": "缺少必需字段", "available_columns": df.columns.tolist()}
        result = (df.loc[(df["channel"] == "online") & (df["units"] >= 3), ["order_id", "net_sales"]]
                    .sort_values(["net_sales", "order_id"], ascending=[False, True]).head(3))
        return {"ok": True, "rows": result.to_dict("records")}
    if operation == "sort_by_column":
        if column not in df.columns:
            return {"ok": False, "error": f"列 {column!r} 不存在", "available_columns": df.columns.tolist()}
        return {"ok": True, "rows": df.sort_values(column).head(5).to_dict("records")}
    return {"ok": False, "error": f"不支持的操作: {operation}", "available_operations": ["groupby_sum", "filter_sort_topk", "sort_by_column"]}
