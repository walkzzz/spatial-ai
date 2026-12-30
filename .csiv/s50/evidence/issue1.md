GREEN 阶段 ipv6 正反例首次运行失败：Python ipaddress.IPv6Address 接受带 %eth0 作用域的地址，反例 2001:db8::1%eth0 未报错；实现改为先拒绝含 % 的 ipv6 后目标用例通过（见 green-target.log）。
