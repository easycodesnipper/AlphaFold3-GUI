from setuptools import setup, find_packages

setup(
    name='afusion',
    version='1.2.6',
    author='Han Wang',
    author_email='marspenman@gmail.com',
    description='AFusion: AlphaFold 3 GUI & Toolkit with Visualization',
    long_description=open('README.md', encoding='utf-8').read(),
    long_description_content_type='text/markdown',
    url='https://github.com/Hanziwww/AlphaFold3-GUI',
    packages=find_packages(include=['afusion', 'afusion.*']),
    include_package_data=True,
    package_data={'afusion': ['examples/*.json']},   # 内置示例模板（examples_ui.py 用）
    install_requires=[
        'streamlit',
        'pandas',
        'loguru',
        'numpy',
        'py3Dmol',
        'biopython',
        'plotly',
        'scipy',        # visualization.py: ConvexHull（表面/口袋计算）
        'numpy-stl',    # visualization.py: 导入 stl.mesh 会失败（模块名 stl）
        'requests',     # utils.py: log_to_ga（已短路，但保留依赖以满足 import）
    ],
    entry_points={
        'console_scripts': [
            'afusion = afusion.cli:main',
        ],
    },
    classifiers=[
        'Programming Language :: Python :: 3',
        'License :: OSI Approved :: GNU General Public License v3 (GPLv3)',
        'Operating System :: POSIX :: Linux',
    ],
    python_requires='>=3.10',
)
