class CommonConstant:
    """
    常用常量

    WWW: www主域
    HTTP: http请求
    HTTPS: https请求
    LOOKUP_RMI: RMI远程方法调用
    LOOKUP_LDAP: LDAP远程方法调用
    LOOKUP_LDAPS: LDAPS远程方法调用
    YES: 是否为系统默认（是）
    NO: 是否为系统默认（否）
    DEPT_NORMAL: 部门正常状态
    DEPT_DISABLE: 部门停用状态
    UNIQUE: 校验是否唯一的返回标识（是）
    NOT_UNIQUE: 校验是否唯一的返回标识（否）
    """

    WWW = 'www.'
    HTTP = 'http://'
    HTTPS = 'https://'
    LOOKUP_RMI = 'rmi:'
    LOOKUP_LDAP = 'ldap:'
    LOOKUP_LDAPS = 'ldaps:'
    YES = 'Y'
    NO = 'N'
    DEPT_NORMAL = '0'
    DEPT_DISABLE = '1'
    UNIQUE = True
    NOT_UNIQUE = False


class HttpStatusConstant:
    """
    返回状态码

    SUCCESS: 操作成功
    CREATED: 对象创建成功
    ACCEPTED: 请求已经被接受
    NO_CONTENT: 操作已经执行成功，但是没有返回数据
    MOVED_PERM: 资源已被移除
    SEE_OTHER: 重定向
    NOT_MODIFIED: 资源没有被修改
    BAD_REQUEST: 参数列表错误（缺少，格式不匹配）
    UNAUTHORIZED: 未授权
    FORBIDDEN: 访问受限，授权过期
    NOT_FOUND: 资源，服务未找到
    BAD_METHOD: 不允许的http方法
    CONFLICT: 资源冲突，或者资源被锁
    UNSUPPORTED_TYPE: 不支持的数据，媒体类型
    ERROR: 系统内部错误
    NOT_IMPLEMENTED: 接口未实现
    WARN: 系统警告消息
    """

    SUCCESS = 200
    CREATED = 201
    ACCEPTED = 202
    NO_CONTENT = 204
    MOVED_PERM = 301
    SEE_OTHER = 303
    NOT_MODIFIED = 304
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    FORBIDDEN = 403
    NOT_FOUND = 404
    BAD_METHOD = 405
    CONFLICT = 409
    UNSUPPORTED_TYPE = 415
    ERROR = 500
    NOT_IMPLEMENTED = 501
    WARN = 601


class JobConstant:
    """
    定时任务常量

    JOB_ERROR_LIST: 定时任务禁止调用模块及违规字符串列表
    JOB_WHITE_LIST: 定时任务允许调用模块列表
    """

    JOB_ERROR_LIST = [
        'app',
        'config',
        'exceptions',
        'import ',
        'middlewares',
        'module_admin',
        'open(',
        'os.',
        'server',
        'sub_applications',
        'subprocess.',
        'sys.',
        'utils',
        'while ',
        '__import__',
        '"',
        "'",
        ',',
        '?',
        ':',
        ';',
        '/',
        '|',
        '+',
        '-',
        '=',
        '~',
        '!',
        '#',
        '$',
        '%',
        '^',
        '&',
        '*',
        '<',
        '>',
        '(',
        ')',
        '[',
        ']',
        '{',
        '}',
        ' ',
    ]
    JOB_WHITE_LIST = ['module_task']


class MenuConstant:
    """
    菜单常量

    TYPE_DIR: 菜单类型（目录）
    TYPE_MENU: 菜单类型（菜单）
    TYPE_BUTTON: 菜单类型（按钮）
    YES_FRAME: 是否菜单外链（是）
    NO_FRAME: 是否菜单外链（否）
    LAYOUT: Layout组件标识
    PARENT_VIEW: ParentView组件标识
    INNER_LINK: InnerLink组件标识
    """

    TYPE_DIR = 'M'
    TYPE_MENU = 'C'
    TYPE_BUTTON = 'F'
    YES_FRAME = 0
    NO_FRAME = 1
    LAYOUT = 'Layout'
    PARENT_VIEW = 'ParentView'
    INNER_LINK = 'InnerLink'


class DataInterfaceConstant:
    # 模块类型（text：文本；table：表格；barChart：柱状图；pieChart：饼状图；lineChart：折线图；tree：树形图）
    SHOW_TYPE_TEXT = "text"
    SHOW_TYPE_TABLE = "table"
    SHOW_TYPE_BAR_CHART = "barChart"
    SHOW_TYPE_PIE_CHART = "pieChart"
    SHOW_TYPE_LINE_CHART = "lineChart"
    SHOW_TYPE_TREE = "tree"
    SHOW_TYPE_BASE_INFO = "baseInfo"  # 企业基本信息固定展示用类型
    SHOW_TYPE_NEWS_INFO = "news"  # 新闻舆情固定展示用类型
    SHOW_TYPE_MULTI_TABLE = "multiTable"  # 一级大分类，两级表格类型
    SHOW_TYPE_BALANCE_SHEET_INFO = "balanceSheetInfo"  # 资产负债表
    SHOW_TYPE_PROFIT_INFO = "profitInfo"  # 利润表

    # 接口ID 天眼查
    TYC_COMPANY_BASE_INFO = 1116  # 工商信息--企业基本信息（接口 1116）
    TYC_EQUITY_RATIO_INFO = 453  # 关系发现--股权结构图（接口 453）
    TYC_ABNORMAL_INFO = 848  # 经营风险--经营异常（接口 848）
    TYC_ILLEGAL_INFO = 846  # 经营风险--严重违法（接口 846）
    TYC_PUNISHMENT_INFO = 1124  # 经营风险--行政处罚（接口 1124）
    TYC_JUDICIAL_RISK_INFO = 1002  # 组合接口--司法风险（接口 1002）
    TYC_LAW_SUIT_INFO = 1114  # 司法风险--法律诉讼（接口 1114）
    TYC_JUDGMENT_DEBTOR_INFO = 839  # 司法风险--被执行人（接口 839）
    TYC_BALANCE_SHEET_INFO = 972  # 上市信息--资产负债表（接口 972）
    TYC_PROFIT_INFO = 971  # 上市信息--利润表（接口 971）
    TYC_BIDS_INFO = 887  # 经营信息--企业招投标信息（接口 887）
    TYC_NEWS_INFO = 943  # 增值服务--新闻舆情（接口 943）

    TYC_COMPANY_BASE_INFO_MOBILE = 818  # 工商信息--企业基本信息（含企业联系方式）（接口 818）
    TYC_COMPANY_HOLDER_INFO = 821  # 工商信息--企业股东（接口 821）
    TYC_COMPANY_CHANGE_INFO = 822  # 工商信息--变更记录（接口 822）
    TYC_JUDICIAL_CASE_INFO = 1041  # 司法风险--司法解析（接口 1041）

    TYC_REQUEST_URL = "http://open.api.tianyancha.com"
    # 接口ID 微风企


class DataToolInterfaceConstant:
    TYC_COMPANY_BASE_INFO = "企业基本信息"  # https://open.tianyancha.com/open/1116
    TYC_COMPANY_EQUITYRATIO = "企业股权结构图"  # 453
    TYC_COMPANY_ABNORMAL = "经营风险数据"  # 848 846 1124
    TYC_COMPANY_JUDICIAL = "司法风险"  # 1003 11114 839
    TYC_COMPANY_STOCK = "企业资产信息"  # 872 971
    TYC_COMPANY_BIDS = "企业标信息"  # 887
    TYC_COMPANY_NEWS = "新闻舆情"  # 943
