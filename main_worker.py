from Backend.worker import process_complaints
#系统下命令：去数据库里找还没处理的新投诉，开始分析它们、更新状态、发邮件。
if __name__ == "__main__":
    process_complaints()