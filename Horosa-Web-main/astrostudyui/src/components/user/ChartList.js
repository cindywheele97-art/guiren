import { Component } from 'react';
import { Row, Col, Table, Popconfirm, Button,  Input, Select, Pagination, } from 'antd';
import { EditOutlined, DeleteOutlined, SelectOutlined, UnorderedListOutlined } from '@ant-design/icons';
import * as AstroText from '../../constants/AstroText';
import * as AstroHelper from '../astro/AstroHelper';
import {TableOddRowBgColor, ServerRoot} from '../../utils/constants';
import {downloadUrl} from '../../utils/request';
import {getStore} from '../../utils/storageutil';
import {randomStr} from '../../utils/helper';
import UploadChartsModal from './UploadChartsModal';
import EditableTags from '../comp/EditableTags';

const Search = Input.Search;
const Option = Select.Option;

class ChartList extends Component{

	constructor(props) {
		super(props);
		this.state = {
			type: 0,
			tag: null,
			name: null,
			dispType: 'user/searchCharts',
		};

		this.clickAdd = this.clickAdd.bind(this);
		this.clickEdit = this.clickEdit.bind(this);
		this.clickRemove = this.clickRemove.bind(this);
		this.clickInfo = this.clickInfo.bind(this);
		this.searchByName = this.searchByName.bind(this);
		this.clickDLFeature = this.clickDLFeature.bind(this);

		this.getExportUrl = this.getExportUrl.bind(this);
		this.clickImport = this.clickImport.bind(this);
		this.onChangeChartType = this.onChangeChartType.bind(this);
		this.onUploaded = this.onUploaded.bind(this);
		this.genTagsOption = this.genTagsOption.bind(this);
		this.filterTagsOption = this.filterTagsOption.bind(this);
		this.onTagChange = this.onTagChange.bind(this);
		this.renderGroup = this.renderGroup.bind(this);

		this.changeShowSize = this.changeShowSize.bind(this);
		this.showTotal = this.showTotal.bind(this);
		this.changePage = this.changePage.bind(this);
	}

	changeShowSize(current, pSize){
		if(this.props.dispatch){
			this.props.dispatch({
				type: this.state.dispType,
				payload: { 
					PageIndex: 1, 
					PageSize: pSize,
					tag: this.state.tag,
					name: this.state.name,
				}
			});	
		}
	}

	showTotal(total, range){
		return (
			<span>
				总共：{this.props.total}&nbsp;条记录
			</span>
		);
	}

	changePage(page, pSize){
		if(this.props.dispatch){
			this.props.dispatch({
				type: this.state.dispType,
				payload: { 
					PageIndex: page, 
					PageSize: pSize,
					tag: this.state.tag,
					name: this.state.name,
				}
			});				
		}
	}



	clickAdd(){
		if(this.props.dispatch){
			this.props.dispatch({
				type: 'astro/openDrawer',
				payload:{ 
					key: 'chartadd',
				},
			});

		}
	}

	clickEdit(rec){
		if(this.props.dispatch){
			this.props.dispatch({
				type: 'astro/openDrawer',
				payload:{ 
					key: 'chartedit',
					record: rec,
				},
			});

		}
	}

	clickDLFeature(rec){
		if(this.props.dispatch){
			this.props.dispatch({
				type: 'astro/openDrawer',
				payload:{ 
					key: 'chartdeeplearn',
					record: rec,
				},
			});

		}
	}

	clickRemove(rec){
		if(this.props.dispatch){
			this.props.dispatch({
				type: 'user/deleteChart',
				payload: rec,
			});

		}
	}

	clickInfo(rec){
		if(this.props.dispatch){
			this.props.dispatch({
				type: 'user/setCurrentChart',
				payload: rec,
			});
		}
	}

	clickImport(rec){
		if(this.props.dispatch){
			this.props.dispatch({
				type: 'user/import',
				payload: rec,
			});
		}
	}

	getExportUrl(e){
		let body = {};
		let url = downloadUrl(`${ServerRoot}/user/charts/export`, {
			body: JSON.stringify(body)
		});
		return url;
	}

	onChangeChartType(val){
		this.setState({
			type: val,
		});
	}

	onUploaded(){
		this.searchByName();
	}

	genTagsOption(){
		const store = getStore();
		const userstate = store.user;
		if(userstate.userInfo === undefined || userstate.userInfo === null){
			return [];
		}
		let tags = userstate.userInfo.group;
		let dom = [];
		if(tags){
			dom = tags.map((item, idx)=>{
				return (
					<Option key={randomStr(8)} value={item}>{item}</Option>
				)
			});
		}

		return dom;
	}

	filterTagsOption(input, option){
		if(option.props.children){
			let val = option.props.children + '';
			let idx = val.toLowerCase().indexOf(input.toLowerCase());
			return idx >= 0;
		}
		return false;
	}

	onTagChange(val){
		this.setState({
			tag: val,
		})
	}

	renderGroup(text, record){
		let txt = record.group;
		if(txt === undefined || txt === null || txt === ''){
			return text;
		}
		try{
			let tags = JSON.parse(txt);
			let dom = (
				<div>
					<EditableTags editable={false} value={tags} />
				</div>
			);
			return dom;	
		}catch(e){
			return txt;
		}
	}


	searchByName(value, evt){
		if(this.props.dispatch){
			let disptype = this.state.dispType;
			if(value === undefined || value === null || value === ''){
				disptype = 'user/fetchCharts';
				this.setState({
					dispType: disptype,
				}, ()=>{
					this.props.dispatch({
						type: disptype,
						payload: {
							tag: this.state.tag,
						},
					});		
				});
	
			}else{
				disptype = 'user/searchCharts';
				this.setState({
					dispType: disptype,
					name: value,
				}, ()=>{
					this.props.dispatch({
						type: disptype,
						payload: {
							name: value,
							tag: this.state.tag,
						},
					});		
				});
			}
		}
	}

	render(){
		let ds = this.props.charts ? this.props.charts : [];
		let columns = [{
			title: '姓名',
			dataIndex: 'name',
			key: 'name',
			width: '20%',
		},{
			title: '性别',
			dataIndex: 'gender',
			key: 'gender',
			width: '6%',
			render: (text, record)=>{
				return AstroText.Gender[text];
			},
		},{
			title: '出生时间',
			dataIndex: 'birth',
			key: 'birth',
			width: '14%',
		},{
			title: '时区',
			dataIndex: 'zone',
			key: 'zone',
			width: '10%',
		},{
			title: '出生地',
			dataIndex: 'pos',
			key: 'pos',
			width: '15%',
			render: (text, record)=>{
				let pos = `经度：${record.lon}，纬度：${record.lat}`;
				let span = (<span>{pos}</span>);
				if(text){
					span = (
						<div>
							<span>{text}</span><br />
							<span>{pos}</span>
						</div>
					);
				}
				return span;
			},
		},{
			title: '标签',
			dataIndex: 'tags',
			key: 'tags',
			width: '15%',
			render: (text, record)=>{
				return this.renderGroup(text, record);
			},
		},{
			title: '公开',
			dataIndex: 'isPub',
			key: 'isPub',
			width: '6%',
			render: (text, record)=>{
				return AstroText.CommBool[text];
			},
		},{
			title: '操作',
			key: 'Action',
			render: (text, record, index)=>{
				let dom = (
					<span>
						<a href={null} onClick={()=>{this.clickInfo(record);}}><SelectOutlined /></a>&emsp;
					</span>
				);
				if(this.props.userInfo && this.props.userInfo.uid === record.creator){
					dom = (
						<span>
							<a href={null} onClick={()=>{this.clickInfo(record);}}><SelectOutlined /></a>&emsp;
							<a href={null} onClick={()=>{this.clickEdit(record);}}><EditOutlined /></a>&emsp;
							<Popconfirm title={`确定删除星盘：${record.name} 吗?`} onConfirm={()=>{this.clickRemove(record);}}>
								<a href={null} ><DeleteOutlined /></a>
							</Popconfirm>&emsp;
							<a href={null} onClick={()=>{this.clickDLFeature(record);}}><UnorderedListOutlined /></a>
						</span>
					);
				}

				return dom;
			},
		}];

		let tbly = this.props.height ? this.props.height - 130 : document.documentElement.clientHeight - 130;

		let downurl = this.getExportUrl();

		let tags = this.genTagsOption();

		let pageSize = this.props.pageSize;
		let pageIndex = this.props.pageIndex;
		let total = this.props.total;

		return (
			<div style={{height: tbly}}>
				<Row gutter={12} style={{marginBottom: 10}}>
					<Col span={4}>
						<Button type="primary" onClick={this.clickAdd}>添加星盘</Button>
					</Col>

					<Col span={10}>
						<Select value={this.state.type} onChange={this.onChangeChartType}>
							<Option value={0}>星阙数据</Option>
						</Select>	
						<UploadChartsModal type={this.state.type} onSuccess={this.onUploaded}>
							<Button>导入星盘</Button>
						</UploadChartsModal>
						<a href={downurl} target='_blank'><Button>导出星盘</Button></a>
					</Col>
					<Col span={4}>
						<Select 
							placeholder='标签' 
							showSearch allowClear
							filterOption={this.filterTagsOption}
							onChange={this.onTagChange}
							style={{width: '100%'}}
						>
							{tags}
						</Select>
					</Col>
					<Col span={6}>
						<Search 
							placeholder='以姓名进行检索' enterButton 
							onSearch={this.searchByName}
						/>
					</Col>
				</Row>
				<Table
					dataSource={ds} columns={columns} 
					rowKey='cid'  
					bordered size='small'
					scroll={{x: '100%', y: tbly }}
					pagination={false}
					onRow={(record, index)=>{
						let rowstyle = {};
						if(index % 2 === 1){
							rowstyle = {
								style: { backgroundColor: TableOddRowBgColor, },
							};
						}
						return {
							...rowstyle,
						}
					}}
				/>					
				<Pagination 
					style={{marginTop:3, textAlign:'center',}}
					pageSizeOptions={['30', '50', '100']}
					showSizeChanger onShowSizeChange={this.changeShowSize} 
					defaultPageSize={pageSize} defaultCurrent={pageIndex}
					total={total} showTotal={this.showTotal} onChange={this.changePage} />

			</div>
		);
	}
}

export default ChartList;

