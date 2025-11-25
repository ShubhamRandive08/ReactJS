import sqlite3
import pandas as pd
import os
from pathlib import Path

class DatabasePopulator:
    def __init__(self, db_path='shipping_database.db'):
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        
    def connect(self):
        """Establish database connection"""
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        
    def disconnect(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            
    def read_spreadsheet(self, file_path):
        """Read spreadsheet with format flexibility"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Spreadsheet not found: {file_path}")
            
        if file_path.suffix in ['.xlsx', '.xls']:
            return pd.read_excel(file_path)
        elif file_path.suffix == '.csv':
            return pd.read_csv(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_path.suffix}")
            
    def create_tables(self):
        """Create database tables"""
        tables = {
            'spreadsheet_0_data': '''
                CREATE TABLE IF NOT EXISTS spreadsheet_0_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_name TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    origin TEXT NOT NULL,
                    destination TEXT NOT NULL,
                    shipping_date DATE NOT NULL,
                    arrival_date DATE NOT NULL
                )
            ''',
            'shipment_data': '''
                CREATE TABLE IF NOT EXISTS shipment_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    shipping_identifier TEXT NOT NULL,
                    product_name TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    origin TEXT NOT NULL,
                    destination TEXT NOT NULL,
                    shipping_date DATE NOT NULL,
                    estimated_arrival DATE NOT NULL
                )
            '''
        }
        
        for table_name, create_stmt in tables.items():
            self.cursor.execute(create_stmt)
            print(f"Table '{table_name}' ensured")
            
    def process_spreadsheet_0(self, spreadsheet_path):
        """Process self-contained spreadsheet 0"""
        print(f"Processing {spreadsheet_path}...")
        
        try:
            df = self.read_spreadsheet(spreadsheet_path)
            
            for _, row in df.iterrows():
                self.cursor.execute('''
                    INSERT INTO spreadsheet_0_data 
                    (product_name, quantity, origin, destination, shipping_date, arrival_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    str(row['product_name']),
                    int(row['quantity']),
                    str(row['origin']),
                    str(row['destination']),
                    str(row['shipping_date']),
                    str(row['arrival_date'])
                ))
                
            print(f"Inserted {len(df)} records from {spreadsheet_path}")
            
        except Exception as e:
            print(f"Error processing {spreadsheet_path}: {e}")
            raise
            
    def process_spreadsheets_1_and_2(self, spreadsheet1_path, spreadsheet2_path):
        """Process dependent spreadsheets 1 and 2"""
        print(f"Processing {spreadsheet1_path} and {spreadsheet2_path}...")
        
        try:
            # Read both spreadsheets
            df1 = self.read_spreadsheet(spreadsheet1_path)  # Products
            df2 = self.read_spreadsheet(spreadsheet2_path)  # Origin/destination
            
            # Merge on shipping identifier
            merged_df = pd.merge(df1, df2, on='shipping_identifier', how='inner')
            
            # Process each shipping identifier group
            inserted_count = 0
            for shipping_id, group in merged_df.groupby('shipping_identifier'):
                # Extract common shipment info
                origin = group.iloc[0]['origin']
                destination = group.iloc[0]['destination']
                shipping_date = group.iloc[0]['shipping_date']
                estimated_arrival = group.iloc[0]['estimated_arrival']
                
                # Insert each product in the shipment
                for _, product_row in group.iterrows():
                    self.cursor.execute('''
                        INSERT INTO shipment_data 
                        (shipping_identifier, product_name, quantity, origin, destination, shipping_date, estimated_arrival)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        str(shipping_id),
                        str(product_row['product_name']),
                        int(product_row['quantity']),
                        str(origin),
                        str(destination),
                        str(shipping_date),
                        str(estimated_arrival)
                    ))
                    inserted_count += 1
                    
            print(f"Inserted {inserted_count} combined records from spreadsheets 1 and 2")
            
        except Exception as e:
            print(f"Error processing spreadsheets 1 and 2: {e}")
            raise
            
    def populate_database(self):
        """Main method to populate the database"""
        try:
            self.connect()
            self.create_tables()
            
            # Process spreadsheets (adjust file paths as needed)
            self.process_spreadsheet_0('spreadsheet_0.xlsx')
            self.process_spreadsheets_1_and_2('spreadsheet_1.xlsx', 'spreadsheet_2.xlsx')
            
            self.conn.commit()
            print("Database population completed successfully!")
            
        except Exception as e:
            print(f"Database population failed: {e}")
            if self.conn:
                self.conn.rollback()
            raise
            
        finally:
            self.disconnect()
            
    def validate_data(self):
        """Validate inserted data"""
        self.connect()
        
        try:
            # Get record counts
            self.cursor.execute("SELECT COUNT(*) FROM spreadsheet_0_data")
            count0 = self.cursor.fetchone()[0]
            
            self.cursor.execute("SELECT COUNT(*) FROM shipment_data")
            count1_2 = self.cursor.fetchone()[0]
            
            print(f"\nValidation Results:")
            print(f"Spreadsheet 0 records: {count0}")
            print(f"Spreadsheet 1 & 2 records: {count1_2}")
            print(f"Total records: {count0 + count1_2}")
            
            # Show sample data
            print(f"\nSample from spreadsheet_0_data:")
            self.cursor.execute("SELECT * FROM spreadsheet_0_data LIMIT 3")
            for row in self.cursor.fetchall():
                print(row)
                
            print(f"\nSample from shipment_data:")
            self.cursor.execute("SELECT * FROM shipment_data LIMIT 3")
            for row in self.cursor.fetchall():
                print(row)
                
        finally:
            self.disconnect()

# Main execution
if __name__ == "__main__":
    populator = DatabasePopulator()
    
    # Populate the database
    populator.populate_database()
    
    # Validate the results
    populator.validate_data()