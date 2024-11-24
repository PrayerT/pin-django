import os
import ezdxf
from ezdxf.addons.drawing import svg

def convert_dwg_to_svg(dwg_file_path, svg_file_path):
    try:
        # 检查 DWG 文件是否存在
        if not os.path.exists(dwg_file_path):
            print(f"Error: The DWG file '{dwg_file_path}' does not exist.")
            return False

        # 读取 DWG 文件
        dwg = ezdxf.readfile(dwg_file_path)
        modelspace = dwg.modelspace()

        # 将内容导出为 SVG 文件
        with open(svg_file_path, 'w') as svg_file:
            svg.export_drawing(modelspace, svg_file)

        print(f"Conversion successful! SVG saved at: {svg_file_path}")
        return True
    except Exception as e:
        print(f"An error occurred during conversion: {e}")
        return False

# 测试函数
def test_dwg_to_svg_conversion():
    # 设置测试 DWG 文件路径和输出 SVG 文件路径
    test_dwg_file = 'Q42190-10小带轮塞规.dwg'  # 请确保该文件存在或使用您自己的 DWG 文件路径
    output_svg_file = 'test_output.svg'
    # 调用转换函数
    result = convert_dwg_to_svg(test_dwg_file, output_svg_file)

    # 验证结果
    if result and os.path.exists(output_svg_file):
        print("Test passed: SVG file was created successfully.")
    else:
        print("Test failed: SVG file was not created.")

# 执行测试
test_dwg_to_svg_conversion()
