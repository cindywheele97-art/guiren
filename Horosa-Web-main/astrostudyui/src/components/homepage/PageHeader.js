import React from 'react';
import {  Avatar, Dropdown, Select, Button, } from 'antd';
import { UserOutlined, LogoutOutlined, SearchOutlined } from '@ant-design/icons';
import * as AstroConst from '../../constants/AstroConst';
import blogo from '../../assets/blogo.jpg';
import * as AstroText from '../../constants/AstroText';
import styles from './PageHeader.less';

const Option = Select.Option;

function PageHeader(props){

	function changeColorTheme(val){
		if(props.dispatch){
			props.dispatch({
				type: 'app/save',
				payload:{ 
					colorTheme: val,
				},
			});		
		}
	}

    function openDrawer(key){
		if(props.dispatch){
			props.dispatch({
				type: 'astro/openDrawer',
				payload:{ 
					key: key,
				},
			});		
		}
	}
	
	function newChart(){
		if(props.dispatch){
			props.dispatch({
				type: 'astro/nowChart',
				payload:{ },
			});		
		}
	}

	
	let pubmenu = [{
		key: 'register',
		label: (<div><UserOutlined />&nbsp;注册</div>)
	},{
		key: 'login',
		label: (<div><UserOutlined />&nbsp;登录</div>)
	},{
		key: 'resetpwd',
		label: (<div><UserOutlined />&nbsp;忘记密码</div>)
	}];

	let usermenu = [{
		key: 'chartlist',
		label: (<div><UserOutlined />&nbsp;我的星盘列表</div>)
	},{
		key: 'chartsgps',
		label: (<div><UserOutlined />&nbsp;我的星盘分布</div>)
	},{
		key: 'chartadd',
		label: (<div><UserOutlined />&nbsp;新增星盘数据</div>)
	},{
		key: 'chartedit',
		label: (<div><UserOutlined />&nbsp;编辑当前星盘</div>)
	},{
		key: 'changeparams',
		label: (<div><UserOutlined />&nbsp;星盘参数修改</div>)
	},{
		key: 'changepwd',
		label: (<div><UserOutlined />&nbsp;密码修改</div>)
	},{
		key: 'divider',
		label: (<hr />),
		disabled: true
	},{
		key: 'logout',
		label: (<div><LogoutOutlined />&nbsp;退出登录</div>)
	}];

	let menu = pubmenu;
	let username = null;
	if(props.userInfo){
		menu = usermenu;
		username = props.userInfo.uid;
	}

	let avatarcomp = null;
	if(props.avatar){
		avatarcomp = (<Avatar size="small" className={styles.avatar} src={props.avatar} />);
	}else{
		avatarcomp = (<Avatar size="small" className={styles.avatar} icon={<UserOutlined />} />);
	}

	let colorOpts = AstroConst.colorThemes.map((opt, idx)=>{
		return (
			<Option key={opt} value={idx}>{opt}</Option>
		);
	});

	const horosaqr = [{
		key: '1',
		label: (<img src={blogo} alt='星阙公众号' style={{width: 200, height:200}} />)
	}];

	return (
		<div className={styles.userbox}>
			<div className={styles.user} style={{left: 30}}>
				<span className={styles.action}>
					<a href="http://home.horosa.com" target='_blank'><Button>星阙网</Button></a>
				</span>
				<span className={styles.action}>
					<Dropdown menu={{items: horosaqr}} placement="bottom" trigger={['click', 'hover']}>
						<span style={{color: '#79848e',}}><Button>公众号</Button></span>
					</Dropdown>				
				</span>
				<span className={styles.action}>
					<a href="http://book.horosa.com" target='_blank'><Button>书库</Button></a>
				</span>

			</div>
			<div className={styles.user} style={{right: 30}}>
				<span className={styles.action} >
					<Button size='small' onClick={()=>{openDrawer('homepage')}}>首页</Button>
				</span>
				<span className={styles.action} >
					<Button size='small' onClick={()=>{openDrawer('memo')}}>批注</Button>
				</span>
				<span className={styles.action} >
					<Select 
						size='small'
						style={{ width: 150 }}
						value={props.colorTheme}
						onChange={changeColorTheme}
					>
						{colorOpts}
					</Select>

				</span>
				<span className={styles.action} >
					<Button size='small' onClick={()=>{openDrawer('commtools')}}>小工具</Button>
				</span>
				<span className={styles.action} >
					<Button size='small' onClick={()=>{openDrawer('selectchartdisplay')}}>星盘组件</Button>
				</span>
				<span className={styles.action} >
					<Button size='small' onClick={()=>{openDrawer('selectplanet')}}>行星选择</Button>
				</span>
				<span className={styles.action} >
					<Button size='small' onClick={()=>{openDrawer('selectasp')}}>相位选择</Button>
				</span>
				<span className={styles.action} >
					<Button size='small' onClick={newChart}>新命盘</Button>
				</span>
				<span className={styles.action} >
					<SearchOutlined onClick={()=>{openDrawer('query')}} />
				</span>
				<Dropdown menu={{
					items: menu, 
					onClick: props.onMenuClick}} 
				>
					<span className={`${styles.action} ${styles.account}`}>
						{avatarcomp}
						<span className={styles.name}>{username}</span>
					</span>
				</Dropdown>
			</div>
		</div>
	);
}

export default PageHeader;