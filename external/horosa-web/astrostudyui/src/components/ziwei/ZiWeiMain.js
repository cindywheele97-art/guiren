import { Component } from 'react';
import { Row, Col, Button, Divider, Tabs,} from 'antd';
import * as Constants from '../../utils/constants';
import request from '../../utils/request';
import {randomStr,} from '../../utils/helper';
import ZiWeiInput from './ZiWeiInput';
import ZiWeiChart from './ZiWeiChart';
import ZWRuleMain from '../ruleziwei/ZWRuleMain';
import TipsBoard from '../comp/TipsBoard';
import * as ZiWeiHelper from './ZiWeiHelper';
import DateTime from '../comp/DateTime';

const TabPane = Tabs.TabPane;

class ZiWeiMain extends Component{
	constructor(props) {
		super(props);
		this.state = {
			result: null,
			rules: null,
			currentDirectionIndex: null,
			indicator: null,
			cnt: 0,
			tips: null,
		};

		this.unmounted = false;

		this.requestZiWei = this.requestZiWei.bind(this);
		this.genParams = this.genParams.bind(this);
		this.onFieldsChange = this.onFieldsChange.bind(this);
		this.onChangeDirection = this.onChangeDirection.bind(this);
		this.getNowDirectionIdx = this.getNowDirectionIdx.bind(this);
		this.genDirectionDom = this.genDirectionDom.bind(this);
		this.indicate = this.indicate.bind(this);
		this.onTipClick = this.onTipClick.bind(this);

		if(this.props.hook){
			this.props.hook.fun = (fields)=>{
				if(this.unmounted){
					return;
				}
				this.requestZiWei(fields);
			};
		}
	}

	onFieldsChange(field){
		if(this.props.dispatch && this.props.fields){
			let flds = {
				fields: {
					...this.props.fields,
					...field,
				}
			};
			this.props.dispatch({
				type: 'astro/save',
				payload: flds
			});
			this.requestZiWei(flds.fields);
		}
	}

	onChangeDirection(value){
		let ind = this.state.indicator;
		let cnt = this.state.cnt;
		this.setState({
			currentDirectionIndex: value,
			indicator: ind,
			cnt: cnt+1,
		});
	}

	genParams(fields){
		let flds = fields ? fields : this.props.fields;
		const params = {
			date: flds.date.value.format('YYYY-MM-DD'),
			time: flds.time.value.format('HH:mm:ss'),
			zone: flds.zone.value,
			lon: flds.lon.value,
			lat: flds.lat.value,
			gpsLat: flds.gpsLat.value,
			gpsLon: flds.gpsLon.value,
			gender: flds.gender.value,
			after23NewDay: 0,
		}
		return params;
	}

	async requestZiWei(fields){
		if(fields === undefined || fields === null){
			return;
		}
		const params = this.genParams(fields);

		const data = await request(`${Constants.ServerRoot}/ziwei/birth`, {
			body: JSON.stringify(params),
		});
		const result = data[Constants.ResultKey]

		const rules = await request(`${Constants.ServerRoot}/ziwei/rules`, {
			body: JSON.stringify({}),
		});

		let currentIdx = this.getNowDirectionIdx(result.chart);

		const st = {
			result: result,
			rules: rules[Constants.ResultKey],
			currentDirectionIndex: currentIdx,
		};


		this.setState(st);
	}

	getNowDirectionIdx(chartobj){
		if(chartobj.birth === undefined || chartobj.birth === null){
			return null;
		}
		let now = new DateTime();
		let y = now.format('YYYY');
		let year = parseInt(y);
		let birth = parseInt(chartobj.birth.substr(0,4));
		let age = year - birth + 1;
		for(let i = 0; i<12; i++){
			let house = chartobj.houses[i];
			if(house.direction[0]<= age && age<=house.direction[1]){
				return i;
			}
		}
		return null;
	}

	genDirectionDom(chart){
		if(chart.houses === undefined || chart.houses === null){
			return null;
		}
		let startidx = chart.lifeHouseIndex;

		let dom = [];
		for(let i=0; i<12; i++){
			let idx = 0;
			if(ZiWeiHelper.isDirCloseWise(chart)){
				idx = (startidx + i) % 12;
			}else{
				idx = (startidx - i + 12) % 12;
			}
			let house = chart.houses[idx];
			let txt1 = house.direction[0] + '~' + house.direction[1];
			let txt2 = house.ganzi + '限';
			let lbl = (
				<Row>
					<Col span={24} style={{textAlign: 'center'}}>{txt1}</Col>
					<Col span={24} style={{textAlign: 'center'}}>{txt2}</Col>
				</Row>
			);
			let btntype = null;
			if(this.state.currentDirectionIndex !== null && this.state.currentDirectionIndex === idx){
				btntype = 'primary';
			}
			let rad = (
				<Col span={8} key={randomStr(8)}>
					<Button 
						type={btntype}
						onClick={()=>{this.onChangeDirection(idx);}} 
						style={{width: '100%', height: 50}}
					>
						{lbl}
					</Button>
				</Col>
			);
			dom.push(rad);
		}
		return dom;
	}

	indicate(zwIndicator){
		this.setState({
			indicator: zwIndicator,
		});
	}

	onTipClick(tipobj){
		this.setState({
			tips: tipobj,
		});
	}

	componentDidMount(){
		this.unmounted = false;
		if(this.props.fields){
			this.requestZiWei(this.props.fields);
		}
	}

	componentWillUnmount(){
		this.unmounted = true;
	}

	render(){
		let height = this.props.height ? this.props.height : 760;
		if(height === '100%'){
			height = 'calc(100% - 70px)'
		}else{
			height = height - 40
		}

		let chart = this.state.result ? this.state.result.chart : {};
		let dirIndex = this.state.currentDirectionIndex;
		let doms = this.genDirectionDom(chart);

		let tipheight = 270;
		let docwid = document.documentElement.clientWidth;
		if(docwid <= 1440){
			tipheight = 120;
		}

		return (
			<div>
				<Row gutter={6}>
					<Col span={16}>
						<ZiWeiChart 
							value={chart} 
							height={height} 
							fields={this.props.fields}  
							dirIndex={dirIndex}
							indicate={this.indicate}
							rules={this.state.rules}
							onTipClick={this.onTipClick}
						/>
					</Col>
					<Col span={8}>
						<Row>
							<Col span={24}>
								<ZiWeiInput 
									fields={this.props.fields} 
									onFieldsChange={this.onFieldsChange}
								/>
							</Col>
						</Row>
						<Divider />
						<Row>
							<Col span={24}>
								<Tabs defaultActiveKey="1" tabPosition='top'>
									<TabPane tab="行运" key="1">
										<Row>
											{doms}
										</Row>										
									</TabPane>
									<TabPane tab="资料参考" key="2">
										<ZWRuleMain height={height} rules={this.state.rules} />
									</TabPane>
								</Tabs>

							</Col>
						</Row>
						<Row>
							<Col span={24}>
								<TipsBoard 
									height={tipheight}
									value={this.state.tips} 
								/>
							</Col>
						</Row>
					</Col>
				</Row>
			</div>

		);
	}
}

export default ZiWeiMain;

