from pathlib import Path
import nbformat as nbf


def build_notebook(target_dir: Path = Path(".")) -> None:
    notebook = nbf.v4.new_notebook()
    notebook["cells"] = [
        nbf.v4.new_markdown_cell(
            "# Ứng dụng Phân tích Tăng trưởng GDP & Lạm phát Việt Nam (1985–2024)\n"
            "Dashboard tương tác xây dựng bằng `ipywidgets` và `Voilà`.\n"
            "- Khám phá bảng dữ liệu và tính toán thống kê mô tả.\n"
            "- 4 chuyên đề phân tích kinh tế vĩ mô chuyên sâu (Biểu đồ 1, 2, 3, 4).\n"
            "- 5 dạng biểu đồ tùy biến (Histogram, Boxplot, Scatter, Line, Bar) cho tệp CSV bất kỳ."
        ),
        nbf.v4.new_code_cell(
            "from dashboard import create_app\n\n"
            "create_app()"
        ),
    ]
    notebook["metadata"] = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python", "version": "3"},
    }
    output_path = target_dir / "app.ipynb"
    with output_path.open("w", encoding="utf-8") as stream:
        nbf.write(notebook, stream)
    print(f"Đã tạo notebook: {output_path.resolve()}")


if __name__ == "__main__":
    build_notebook(Path("."))
