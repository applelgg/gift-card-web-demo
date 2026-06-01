# 简单学生管理系统

基于 `FastAPI + HTML/CSS/JavaScript` 的最小可运行学生管理系统示例。

## 功能

- 新增学生
- 查看学生列表
- 编辑学生
- 删除学生

## 运行方式

1. 进入项目目录

```bash
cd student_management_system
```

2. 安装依赖

```bash
python3 -m pip install -r requirements.txt
```

3. 启动服务

```bash
uvicorn main:app --reload
```

4. 浏览器访问

```text
http://127.0.0.1:8000
```

## 接口

- `GET /api/students` 获取全部学生
- `POST /api/students` 新增学生
- `PUT /api/students/{student_id}` 更新学生
- `DELETE /api/students/{student_id}` 删除学生

> 当前数据使用内存存储，重启服务会清空。后续可接入 SQLite/MySQL。
