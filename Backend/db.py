from sqlalchemy import create_engine#创建数据库连接引擎
from sqlalchemy.orm import sessionmaker, declarative_base
#创建数据库会话工厂   创建模型类的基类

#告诉 SQLAlchemy，我们要连接的数据库在哪里
#数据库类型是SQLite  :///：SQLAlchemy的SQLite连接格式 ./complaints.db:数据库文件在当前项目目录下，名字叫complaints.db
DATABASE_URL = "sqlite:///./complaints.db"

#根据数据库地址，创建一个数据库连接引擎。
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine)#出来的会话都是连到前面那个engine指向的数据库，创建一个基于 engine 的数据库会话工厂。

Base = declarative_base()
