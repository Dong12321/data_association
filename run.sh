#!/bin/bash

# 设置颜色
GREEN="\033[0;32m"
YELLOW="\033[1;33m"
RED="\033[0;31m"
NC="\033[0m" # No Color

# 打印带颜色的消息
echo_color() {
    echo -e "${1}${2}${NC}"
}

# 检查是否安装了Docker和Docker Compose
if ! command -v docker &> /dev/null || ! command -v docker-compose &> /dev/null; then
    echo_color "$RED" "错误: 请先安装Docker和Docker Compose"
    exit 1
 fi

# 显示菜单
show_menu() {
    echo_color "$GREEN" "\n===== Flask中大型Web后端模板项目 ====="
    echo_color "$GREEN" "1. 构建并启动服务"
    echo_color "$GREEN" "2. 停止服务"
    echo_color "$GREEN" "3. 查看日志"
    echo_color "$GREEN" "4. 重建数据库"
    echo_color "$GREEN" "5. 运行测试"
    echo_color "$GREEN" "0. 退出"
    echo_color "$GREEN" "==================================\n"
    echo -n "请选择操作 [0-5]: "
}

# 构建并启动服务
start_services() {
    echo_color "$YELLOW" "\n正在构建并启动服务..."
    docker-compose up -d --build
    if [ $? -eq 0 ]; then
        echo_color "$GREEN" "服务已成功启动!"
        echo_color "$GREEN" "API地址: http://localhost:5000/api/v1"
        echo_color "$GREEN" "健康检查: http://localhost:5000/api/v1/health"
    else
        echo_color "$RED" "启动服务失败，请检查错误信息。"
    fi
}

# 停止服务
stop_services() {
    echo_color "$YELLOW" "\n正在停止服务..."
    docker-compose down
    if [ $? -eq 0 ]; then
        echo_color "$GREEN" "服务已停止。"
    else
        echo_color "$RED" "停止服务失败，请检查错误信息。"
    fi
}

# 查看日志
view_logs() {
    echo_color "$YELLOW" "\n显示日志 (按Ctrl+C退出)..."
    docker-compose logs -f
}

# 重建数据库
rebuild_database() {
    echo_color "$YELLOW" "\n正在重建数据库..."
    echo_color "$RED" "警告: 这将删除所有现有数据!"
    read -p "确定要继续吗? [y/N] " confirm
    if [[ $confirm =~ ^[Yy]$ ]]; then
        docker-compose down
        docker volume rm data-association_mysql-data
        docker-compose up -d
        echo_color "$GREEN" "数据库已重建。"
    else
        echo_color "$YELLOW" "操作已取消。"
    fi
}

# 运行测试
run_tests() {
    echo_color "$YELLOW" "\n运行测试..."
    docker-compose run --rm web pytest
}

# 主循环
while true; do
    show_menu
    read choice
    case $choice in
        1) start_services ;;
        2) stop_services ;;
        3) view_logs ;;
        4) rebuild_database ;;
        5) run_tests ;;
        0) echo_color "$GREEN" "\n再见!\n"; exit 0 ;;
        *) echo_color "$RED" "\n无效选择，请重试。" ;;
    esac
    echo
    read -p "按Enter键继续..."
done