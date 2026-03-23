@api.route('/items/<item_id>', methods=['GET']) 
def get_item_controller(item_id):
    item_data = ItemService.fetch_auction_item(item_id)
    if not item_data:
        return jsonify({"error": "Invalid input or item not found"}), 404
    return jsonify(item_data)

class ItemService:
    @staticmethod
    def fetch_auction_item(raw_id_str):
        if not raw_id_str.isdigit():
            return None

        safe_id = int(raw_id_str)
        
        if safe_id <= 0 or safe_id > 999999:
            return None
        
        query = f"SELECT id, name_enus FROM tblDBCItem WHERE id = {safe_id} AND auctionable = true;"
        
        return Database.execute_raw(query)

class Database:
    @staticmethod
    def execute_raw(sql_query):
        cursor = mysql.connection.cursor()
        cursor.execute(sql_query) 
        return cursor.fetchone()