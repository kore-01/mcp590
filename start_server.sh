#!/bin/bash
# MCP 服务器启动脚本
# 使用方法: ./start_server.sh [start|stop|restart|status]

REMOTE_DIR="/www/wwwroot/stock-analysis-mcp"
PID_FILE="$REMOTE_DIR/server.pid"
LOG_FILE="$REMOTE_DIR/logs/server.log"

case "$1" in
    start)
        echo "启动 MCP 服务器..."
        cd $REMOTE_DIR
        source venv/bin/activate
        nohup python server_sse.py > $LOG_FILE 2>&1 &
        echo $! > $PID_FILE
        echo "✓ 服务已启动 (PID: $!)"
        echo "✓ 日志: $LOG_FILE"
        sleep 2
        curl -s -o /dev/null -w "%{http_code}" http://localhost:8081/sse | grep -q "200" && echo "✓ 服务运行正常" || echo "⚠ 服务可能未正常启动，请检查日志"
        ;;
    stop)
        if [ -f "$PID_FILE" ]; then
            PID=$(cat $PID_FILE)
            echo "停止 MCP 服务器 (PID: $PID)..."
            kill $PID 2>/dev/null && echo "✓ 已停止" || echo "⚠ 进程不存在"
            rm -f $PID_FILE
        else
            echo "⚠ 未找到 PID 文件，尝试查找进程..."
            pkill -f "server_sse.py" && echo "✓ 已停止" || echo "⚠ 未找到运行中的进程"
        fi
        ;;
    restart)
        $0 stop
        sleep 1
        $0 start
        ;;
    status)
        if [ -f "$PID_FILE" ]; then
            PID=$(cat $PID_FILE)
            if ps -p $PID > /dev/null 2>&1; then
                echo "✓ MCP 服务器运行中 (PID: $PID)"
                echo "✓ 端口: 8081"
                curl -s http://localhost:8081/sse -m 2 > /dev/null && echo "✓ SSE 端点正常" || echo "⚠ SSE 端点无响应"
            else
                echo "⚠ 进程不存在 (PID: $PID)"
            fi
        else
            echo "⚠ 未找到 PID 文件"
            pgrep -f "server_sse.py" > /dev/null && echo "✓ 但发现运行中的进程" || echo "✗ 服务未运行"
        fi
        ;;
    *)
        echo "使用方法: $0 {start|stop|restart|status}"
        exit 1
        ;;
esac
