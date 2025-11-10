from flask import Blueprint, jsonify
from flasgger import swag_from

model_bp = Blueprint('models', __name__, url_prefix='/api')

@model_bp.route('/models', methods=['GET'])
def get_models():
    """
    获取模型列表
    ---
    tags:
      - Models
    parameters:
      - name: page
        in: query
        type: integer
        required: false
        default: 1
        description: 页码
      - name: page_size
        in: query
        type: integer
        required: false
        default: 10
        description: 每页数量
    responses:
      200:
        description: 模型列表
        schema:
          type: object
          properties:
            success:
              type: boolean
            data:
              type: array
              items:
                type: object
    """
    pass