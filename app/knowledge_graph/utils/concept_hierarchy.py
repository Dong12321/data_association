# -*- coding: utf-8 -*-
# @Time    : 2025/7/8 16:40
# @Author  : HuLei
# @File    :concept_hierarchy.py
# @Project : data-association
# License: MIT

from typing import List, Tuple, Dict
from collections import defaultdict
from ..models import Concept
from app.extensions import db


def get_concept_chain_map(concept_ids: set) -> Dict[int, Tuple[str, str]]:
    """
    批量获取概念链映射表（字符串格式）
    :param concept_ids: 需要查询的概念ID集合
    :return: 字典 {概念ID: (概念链字符串, 概念链字符串)}  # 现在中英文合并，都返回相同的name字段
    """
    if not concept_ids:
        return {}

    # 第一步：找出所有需要查询的概念（当前概念及其所有祖先）
    all_concept_ids = set()
    concept_parents = {}

    # 先查询所有起始概念
    start_concepts = Concept.query.filter(Concept.id.in_(concept_ids)).all()
    for concept in start_concepts:
        all_concept_ids.add(concept.id)
        concept_parents[concept.id] = concept.parent_id

    # 使用集合处理所有祖先概念
    pending_parents = set(concept_parents.values())
    while pending_parents:
        # 移除0和None
        next_level = {pid for pid in pending_parents if pid is not None and pid != 0}
        if not next_level:
            break

        # 查询这一级的祖先
        parents = Concept.query.filter(Concept.id.in_(next_level)).all()
        pending_parents = set()

        for concept in parents:
            all_concept_ids.add(concept.id)
            # 记录父ID用于下一级
            concept_parents[concept.id] = concept.parent_id
            if concept.parent_id not in all_concept_ids:
                pending_parents.add(concept.parent_id)

    # 第二步：批量获取所有相关概念
    concepts = Concept.query.filter(Concept.id.in_(all_concept_ids)).all()
    concept_map = {c.id: c for c in concepts}

    # 第三步：为每个起始概念构建概念链并转换为字符串
    result = {}
    for cid in concept_ids:
        chain = []
        current_id = cid

        # 从当前概念一直追踪到根概念
        while current_id in concept_map:
            concept = concept_map[current_id]
            chain.append(concept.name)  # 使用中英文合并后的统一name字段
            # 转向父概念
            current_id = concept.parent_id
            # 检查是否已经到顶部
            if not current_id or current_id == 0:
                break

        # 将列表转换为箭头分隔的字符串
        # 中英文合并后，两个链都使用相同的name字段
        chain_str = " ← ".join(chain)  # 使用箭头符号

        # 存储结果 - 现在中英文相同
        result[cid] = (chain_str, chain_str)

    return result


def build_concept_chain(concept_id: int) -> Tuple[List[str], List[str]]:
    """
    构建单个概念的概念链（返回列表格式）
    :param concept_id: 概念ID
    :return: (概念链列表, 概念链列表)  # 中英文合并后都返回相同的name字段列表
    """
    chain = []
    current_id = concept_id

    # 遍历概念链直到根节点
    while current_id:
        concept = Concept.query.get(current_id)
        if not concept:
            break

        # 添加到链的末尾（当前概念在前）
        chain.append(concept.name)  # 使用中英文合并后的统一name字段

        # 转向父概念
        current_id = concept.parent_id
        # 检查是否已经到顶部
        if current_id == 0:
            current_id = None

    # 中英文合并后，两个链都相同
    return chain, chain