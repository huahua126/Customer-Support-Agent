#在后端里定义了一批API接口，专门负责前后端之间的数据交互。
from fastapi import FastAPI,HTTPException,Query
from pydantic import BaseModel, EmailStr
from fastapi.middleware.cors import CORSMiddleware

from .db import SessionLocal, engine
from .models import Base
from .crud import create_complaint,get_all_complaints,get_complaint_by_id,get_complaints_by_email,update_complaint,delete_complaint,get_metrics_summary,get_status_breakdown,get_priority_breakdown,get_daily_trend
from .schemas import ComplaintResponse,ComplaintUpdate,MetricsSummary,StatusBreakdown,PriorityBreakdown,DailyTrend
from typing import List, Optional

Base.metadata.create_all(bind=engine)
#整个后端程序本体，一个大容器
app = FastAPI(
    title="智能客服投诉处理系统接口",
    description="该系统用于接受客户投诉，分析投诉内容，生成处理接口并提供统计查询接口",
    version="1.0.0"
)
#生活化例子：FastAPI办公楼模板，app是你的整栋楼，add_middleware 是给大门口安装保安系统，CORSMiddleware 是检查来访来源的保安队长
#对象.方法（），为app添加一个中间件
app.add_middleware(
    CORSMiddleware,#添加的中间件,该中间件作用是整个后端大门口加一个门卫规则，允许前端网页跨端口访问后端，解决前后端跨域访问问题。比如浏览器来请求后端时：先经过中间件看看这个请求合不合法，合法才放进去找真正的接口函数
    allow_origins=[
        "http://localhost:5173",#这样前端页面地址（5173，3000）才能正常访问我的后端8000接口
        "http://localhost:3000",
        "http://localhost:5174",
    ],
    allow_credentials=True,#如果前端页面访问后端时，允许顺便带上cookie/session身份凭证。
    allow_methods=["*"],#允许前端访问后端时的操作，*就是全部都允许
    allow_headers=["*"],#当前端customer页面提交投诉时，会发这种请求：json信息（email,order_id,compiain_test）,浏览器常还会顺手带一个很重要的请求头Content-Type: application/json(我发给你的内容是 JSON 格式),允许前端把 Content-Type: application/json 这种头信息带给后端。

)

class ComplaintInput(BaseModel):
    email: EmailStr
    order_id: str
    complaint_text: str

#get:取数据  Post:提交新数据 Patch：修改部分数据 Delete:删除数据
#没有@:在这个FastAPI为app的应用里，定义一个POST类型的接口，它的路径叫/complaints，没有@还不知道收到这个请求以后，到底该执行哪个函数，轮到@出场了。
@app.post("/complaints")  #@是Python的装饰器语法，用一个额外的机制去处理下面定义的函数。下面这个函数定义出来以后，不是直接原样放着，而是要先交给 app.post("/complaints") 返回的装饰器去处理。
def submit_complaint(data: ComplaintInput):
    db = SessionLocal()#得到一个数据库会话对象db，数据库会话（session）：程序和数据库之间的一次工作连接 / 工作上下文
    complaint = create_complaint(
        db,
        data.email,
        data.order_id,
        data.complaint_text
    )
    db.close()
    """
    - 先领钥匙:先创建数据库会话
    - 再去档案室:用这个会话去办事
    - 最后还钥匙:办完关闭会话
    """
    return {
        "message": "Complaint submitted successfully",
        "complaint_id": complaint.id
    }
"""
第一步：先定义普通函数 submit_complaint
第二步：执行app.post("/complaints"),返回一个“装饰器函数”(FastAPI先造出一个“路由登记器),让登记器知道是个POST路由，路径是/complains，但它还差一个东西：用哪个函数来处理
第三步：把submit_complaint交给这个登记器，做一件关键的事：在FastAPI的路由表里登记：当收到POST/complaints 请求时，就调用这个函数。所以“装饰”的核心动作，不是修改函数内容，而是把这个函数登记到 FastAPI 的路由系统里。
第四步：把处理后的结果重新赋值回去  这个函数已经不再只是普通函数，相当于@：多了一个“接口处理器”的身份。
类比：
这就像在大厅里挂了一个牌子：
投诉提交窗口
只要有人拿着“新投诉材料”来这个窗口，就由下面那个工作人员接待。
"""
@app.get("/complaints", response_model=List[ComplaintResponse])
def list_complaints(
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None)
):
    db = SessionLocal()
    complaints = get_all_complaints(db, status, priority)
    db.close()
    return complaints


@app.get("/complaints/{complaint_id}", response_model=ComplaintResponse)
def get_complaint(complaint_id: str):
    db = SessionLocal()
    complaint = get_complaint_by_id(db, complaint_id)
    db.close()

    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")

    return complaint


@app.patch("/complaints/{complaint_id}", response_model=ComplaintResponse)
def update_complaint_api(
    complaint_id: str,
    data: ComplaintUpdate
):
    db = SessionLocal()
    complaint = update_complaint(
        db,
        complaint_id,
        data.status,
        data.priority
    )
    db.close()

    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")

    return complaint


@app.delete("/complaints/{complaint_id}")
def delete_complaint_api(complaint_id: str):
    db = SessionLocal()
    success = delete_complaint(db, complaint_id)
    db.close()

    if not success:
        raise HTTPException(status_code=404, detail="Complaint not found")

    return {"message": "Complaint deleted successfully"}


@app.get(
    "/complaints/by-email/{email}",
    response_model=List[ComplaintResponse]
)
def get_complaints_for_customer(email: str):
    db = SessionLocal()
    complaints = get_complaints_by_email(db, email)
    db.close()
    return complaints

@app.get("/analytics/summary", response_model=MetricsSummary)
def analytics_summary():
    db = SessionLocal()
    data = get_metrics_summary(db)
    db.close()
    return data
"""
它一般会去算类似这些东西：
一共有多少投诉
多少条已解决
多少条已升级
多少条spam
各种占比
所以这一步是在“做总览统计
"""

@app.get("/analytics/status", response_model=StatusBreakdown)
def analytics_by_status():
    db = SessionLocal()
    data = get_status_breakdown(db)
    db.close()
    return {"by_status": data}
"""
按状态分组统计。
也就是说，它更关注：
new 有多少
resolved 有多少
escalated 有多少
spam 有多少
"""

@app.get("/analytics/priority", response_model=PriorityBreakdown)
def analytics_by_priority():
    db = SessionLocal()
    data = get_priority_breakdown(db)
    db.close()
    return {"by_priority": data}


@app.get("/analytics/trends", response_model=List[DailyTrend])
def analytics_trends():
    db = SessionLocal()
    data = get_daily_trend(db)
    db.close()
    return data
"""
summary：总体统计
status：按状态统计
priority：按优先级统计
trends：按时间趋势统计
实现套路：开数据库会话 → 调 CRUD 统计函数 → 关会话 → 返回结果
"""