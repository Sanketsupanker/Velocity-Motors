import pymysql

# Ensure PyMySQL satisfies Django's mysqlclient version check cleanly.
pymysql.version_info = (2, 2, 7, 'final', 0)
pymysql.install_as_MySQLdb()
